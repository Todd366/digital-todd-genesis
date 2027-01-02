"""
interfaces/web/server.py

Local-only web UI for Digital Todd.

Deliberately dependency-free (pure standard library) so this
doesn't require installing Flask/FastAPI/etc on-device. Serves
the existing web/index.html shell and exposes a single JSON
endpoint that calls the real ConversationEngine -- the same
engine the CLI uses, so behavior is identical either way.

Binds to 127.0.0.1 by default: reachable only from a browser on
this same phone, nothing exposed to the network. This is the
"phone-only" option -- fully offline, nothing leaves the device.

Run with:
    python3 -m interfaces.web.server
Then open http://127.0.0.1:8420 in a browser on the phone.
"""

from __future__ import annotations

import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from runtime.conversation.engine import ConversationEngine


WEB_DIR = Path(__file__).resolve().parent.parent.parent / "web"
INDEX_FILE = WEB_DIR / "index.html"

HOST = "127.0.0.1"
PORT = 8420

# Delay between streamed words, purely cosmetic (typing feel).
# The model call itself is still fully blocking underneath --
# see the note on _send_streamed_text below for why.
STREAM_WORD_DELAY = 0.012
MAX_REQUEST_BYTES = 64 * 1024
# The handler shares one mutable conversation engine across request threads.
# Serialize turns so history, routing state, and persistence stay ordered.
_ENGINE_LOCK = threading.RLock()


def _parse_chat_request(raw: bytes):
    """Return (status, message) for a bounded JSON chat request."""
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, ""

    if not isinstance(payload, dict):
        return 400, ""

    message = payload.get("message")
    if not isinstance(message, str):
        return 400, ""

    message = message.strip()
    if not message:
        return 400, ""

    return 200, message


def _parse_chat_payload(raw: bytes):
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, "", ""
    if not isinstance(payload, dict):
        return 400, "", ""
    message = payload.get("message")
    session_id = payload.get("session_id")
    if not isinstance(message, str):
        return 400, "", ""
    message = message.strip()
    if not message:
        return 400, "", ""
    if session_id is not None and not isinstance(session_id, str):
        return 400, "", ""
    return 200, message, str(session_id or "").strip()


def _parse_session_request(raw: bytes):
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, ""
    if not isinstance(payload, dict):
        return 400, ""
    name = payload.get("name")
    if name is not None and not isinstance(name, str):
        return 400, ""
    return 200, str(name or "").strip()


class DigitalToddHandler(BaseHTTPRequestHandler):

    # HTTP/1.1 is required for chunked transfer encoding.
    protocol_version = "HTTP/1.1"

    # Shared across all requests/threads -- one conversation
    # engine, same as the CLI would use for a single session.
    engine: ConversationEngine = None

    def _send_json(self, status: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str):
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            self.send_error(404, "Not found")
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_streamed_text(self, text: str):
        # NOTE on what this actually is: model_bridge.generate()
        # is still a single blocking subprocess.run() call under
        # the hood -- its prompt/banner-cleaning logic works on
        # the full accumulated output and isn't safe to rewrite
        # into a token-by-token parser without real risk of
        # breaking already-tested behavior. So the model call
        # itself does not stream. What streams is the DELIVERY
        # of the already-complete, already-cleaned answer to the
        # browser -- a typing-reveal, not live token generation.
        # Still a real, honest UX improvement (no more frozen
        # multi-second wait), just not literal model streaming.
        self.send_response(200)
        self.send_header(
            "Content-Type", "text/plain; charset=utf-8"
        )
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()

        # Split keeping whitespace (including newlines) as its
        # own tokens, so exact formatting reconstructs perfectly
        # when the client concatenates chunks back together.
        tokens = re.split(r"(\s+)", text)

        try:
            for token in tokens:
                if not token:
                    continue

                data = token.encode("utf-8")
                self.wfile.write(f"{len(data):x}\r\n".encode())
                self.wfile.write(data)
                self.wfile.write(b"\r\n")
                self.wfile.flush()

                if token.strip():
                    time.sleep(STREAM_WORD_DELAY)

            self.wfile.write(b"0\r\n\r\n")
            self.wfile.flush()

        except (BrokenPipeError, ConnectionResetError):
            # Person navigated away mid-response -- not an error.
            pass

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send_file(INDEX_FILE, "text/html; charset=utf-8")
            return
        if self.path == "/api/health":
            try:
                from core.identity.system_integrity import audit_system_integrity
                integrity = audit_system_integrity()
            except Exception as exc:
                integrity = {
                    "status": "degraded",
                    "integrity_errors": 1,
                    "detail": str(exc),
                }
            self._send_json(200, {
                "status": "ok" if integrity["status"] == "operational" else "degraded",
                "service": "digital-todd",
                "local": True,
                "integrity": integrity,
            })
            return
        if self.path == "/api/status":
            engine = self.engine
            bridge = getattr(engine, "model_bridge", None)
            connected = bool(getattr(bridge, "connected", False))
            thread = getattr(engine, "_thread_mem", None)
            try:
                from core.identity.system_integrity import audit_system_integrity
                integrity = audit_system_integrity()
            except Exception as exc:
                integrity = {
                    "status": "degraded",
                    "integrity_errors": 1,
                    "checks": [{
                        "component": "integrity_audit",
                        "status": "integrity_error",
                        "detail": str(exc),
                    }],
                }
            self._send_json(200, {
                "status": "ready" if connected else "limited",
                "model": getattr(bridge, "model_name", None),
                "runtime": "llama.cpp (server mode)" if connected else "deterministic fallback",
                "local": True,
                "connected": connected,
                "context_size": getattr(bridge, "context_size", None),
                "max_tokens": getattr(bridge, "max_tokens", None),
                "session_id": getattr(thread, "session_id", None),
                "integrity": integrity,
            })
            return
        if self.path == "/api/sessions":
            from core.conversation.thread_memory import ThreadMemory
            self._send_json(200, {
                "sessions": ThreadMemory.list_sessions(limit=20),
            })
            return
        if self.path == "/api/caretaker":
            try:
                engine = getattr(self, "engine", None)
                if engine is None or not getattr(
                    getattr(engine, "model_bridge", None), "speaker", None
                ):
                    raise RuntimeError("caretaker state is unavailable")
                is_todd = bool(
                    getattr(engine.model_bridge.speaker, "is_todd", False)
                )
                if not is_todd:
                    self._send_json(403, {
                        "error": "Caretaker state is available only to Todd.",
                    })
                    return
                from core.caretaker.state import CaretakerState
                import uuid
                state = CaretakerState()
                runtime_id = getattr(engine, "_caretaker_runtime_id", None)
                if runtime_id is None:
                    runtime_id = str(uuid.uuid4())
                    engine._caretaker_runtime_id = runtime_id
                recovered = state.recover_after_restart(runtime_id)
                payload = state.summary()
                payload["recovered_work_ids"] = recovered
            except Exception as exc:
                self._send_json(503, {
                    "status": "degraded",
                    "error": f"Caretaker state is unavailable: {exc}",
                })
                return
            self._send_json(200, payload)
            return

        self.send_error(404, "Not found")

    def do_POST(self):
        if self.path not in (
            "/api/chat",
            "/api/session/new",
            "/api/session/open",
        ):
            self.send_error(404, "Not found")
            return

        try:
            length_header = self.headers.get("Content-Length")
            length = int(length_header) if length_header is not None else -1
        except (TypeError, ValueError):
            self._send_json(400, {"error": "Invalid Content-Length."})
            return

        if length < 0:
            self._send_json(400, {"error": "Invalid Content-Length."})
            return
        if length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "Request body is too large."})
            return

        raw = self.rfile.read(length)
        if self.path in ("/api/session/new", "/api/session/open"):
            status, name = _parse_session_request(raw)
            if status != 200:
                self._send_json(400, {"error": "Invalid request body or session name."})
                return
            try:
                with _ENGINE_LOCK:
                    if self.path == "/api/session/open":
                        thread = self.engine.open_thread(name)
                    else:
                        thread = self.engine.new_thread(name)
            except Exception as exc:
                self._send_json(500, {"error": f"Session error: {exc}"})
                return
            if thread is None:
                self._send_json(400, {"error": "A valid session name is required."})
                return
            self._send_json(200, {
                "session_id": thread.session_id,
                "turn_count": len(thread.turns),
            })
            return

        payload_status, message, session_id = _parse_chat_payload(raw)
        if payload_status != 200:
            self._send_json(payload_status, {"error": "Invalid request body or message."})
            return

        try:
            with _ENGINE_LOCK:
                if session_id:
                    self.engine.open_thread(session_id)
                response = self.engine.answer(message)
        except Exception as e:
            self._send_json(500, {"error": f"Engine error: {e}"})
            return

        self._send_streamed_text(response)

    def log_message(self, format, *args):
        # Quiet, single-line request logging instead of the
        # default verbose BaseHTTPRequestHandler format.
        print(f"[web] {self.address_string()} {format % args}")


def main():

    from core.identity.speaker_auth import resolve_cli_speaker
    from core.identity.identity_journal import record_session

    speaker_name, is_todd, verified = resolve_cli_speaker("Todd")
    DigitalToddHandler.engine = ConversationEngine(
        speaker_name=speaker_name, is_todd=is_todd
    )
    record_session(is_todd, verified, "web")

    server = ThreadingHTTPServer((HOST, PORT), DigitalToddHandler)

    print(f"Digital Todd web UI running at http://{HOST}:{PORT}")
    print("Local only -- reachable from this device only.")
    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
        server.shutdown()
    finally:
        engine = DigitalToddHandler.engine
        close = getattr(engine, "close", None)
        if callable(close):
            close()


if __name__ == "__main__":
    main()
