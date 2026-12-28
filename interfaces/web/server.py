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

        self.send_error(404, "Not found")

    def do_POST(self):
        if self.path != "/api/chat":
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
        status, message = _parse_chat_request(raw)
        if status != 200:
            self._send_json(status, {"error": "Invalid request body or message."})
            return

        try:
            with _ENGINE_LOCK:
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


if __name__ == "__main__":
    main()
