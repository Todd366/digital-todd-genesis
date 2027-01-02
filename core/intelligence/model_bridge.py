import glob
import json
import os
import sys
import threading
import time
import subprocess
import socket
import urllib.request
import urllib.error

from core.identity.identity_loader import identity_as_prompt_line
from core.identity.speaker_context import SpeakerContext
from core.identity.todd_profile import ToddProfile
from core.intelligence import bridge_diag


class ModelBridge:

    def __init__(self):
        self.name = "Local Model Bridge"
        self.connected = False
        self.model_name = None
        self.model_path = None

        self.llama_server = "llama-server"

        self.model_repo = (
            "Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M"
        )

        from core.intelligence import model_settings as _mst
        self.threads = _mst.threads()
        from core.intelligence import model_settings as _ms
        (self.context_size, self.max_tokens,
         self.settings_note) = _ms.resolve(avail_mb=self._mem_available_mb())
        if self.settings_note:
            sys.stderr.write("[model] " + self.settings_note + "\n")
        # Local inference is deliberately bounded: a stalled model should
        # return quickly enough for the engine to use its grounded fallback
        # instead of freezing the whole conversation.
        self.timeout = 120

        self.server_port = int(os.environ.get("DT_LLAMA_PORT", "8090"))
        self.server_url = (
            f"http://127.0.0.1:{self.server_port}"
        )
        self.server_process = None
        self.server_startup_timeout = 90

        self.speaker = SpeakerContext()
        self.todd_profile = ToddProfile()
        # B8: llama-server runs -np 1, so warm-up and real calls are serialised
        # client-side; the request timeout starts only after the slot is ours.
        self._gen_lock = threading.Lock()
        self.queue_wait = 150
        # B8: profile/journal prompt lines are frozen per session so the system
        # prefix stays byte-identical to the warm-up prefix (prompt cache).
        self._frozen_ctx = {}

    def set_speaker(self, name: str, is_todd: bool = False):
        self.speaker.set(name, is_todd)
        self._frozen_ctx = {}

    def _find_local_model_file(self):
        repo = self.model_repo.split(":")[0]

        cache_dir_name = (
            "models--" + repo.replace("/", "--")
        )

        search_pattern = os.path.expanduser(
            f"~/.cache/huggingface/hub/{cache_dir_name}"
            f"/snapshots/*/*.gguf"
        )

        matches = glob.glob(search_pattern)

        return matches[0] if matches else None

    def _server_is_healthy(self):

        try:

            request = urllib.request.Request(
                f"{self.server_url}/health"
            )

            with urllib.request.urlopen(
                request, timeout=3
            ) as response:

                body = json.loads(
                    response.read().decode("utf-8")
                )

                return body.get("status") == "ok"

        except Exception:
            return False

    def _start_server(self):
        """
        Starts llama-server as a background process if one isn't
        already answering health checks on this port, then polls
        until it's actually ready. Replaces spawning a fresh
        llama-cli subprocess (reloading the model from disk) per
        message -- the model now loads once and stays resident,
        and returns clean structured JSON instead of human-
        terminal text needing fragile parsing.
        """

        if self._server_is_healthy():
            return True

        if os.environ.get("DT_NO_SERVER_START") == "1":
            return False

        if not self.model_path:
            return False

        from core.intelligence import model_settings as _mst

        command = [
            self.llama_server,
            "-m", self.model_path,
            "-c", str(self.context_size),
            "-t", str(self.threads),
            "-np", "1",
            "--port", str(self.server_port),
        ] + _mst.llama_extra()

        try:

            _log_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(
                    os.path.abspath(__file__)))),
                "logs",
            )
            os.makedirs(_log_dir, exist_ok=True)
            _server_log = open(
                os.path.join(_log_dir, "llama_server.log"), "ab"
            )

            self.server_process = subprocess.Popen(
                command,
                stdout=_server_log,
                stderr=_server_log,
            )

        except FileNotFoundError:
            return False

        deadline = time.time() + self.server_startup_timeout

        while time.time() < deadline:

            if self._server_is_healthy():
                return True

            time.sleep(2)

        return False

    def connect(self, model_name=None):

        if model_name:
            self.model_name = model_name
        else:
            self.model_name = self.model_repo

        self.model_path = self._find_local_model_file()

        server_ready = self._start_server()

        self.connected = server_ready

        return {
            "status": "connected" if server_ready else "error",
            "model": self.model_name,
            "model_path": self.model_path,
            "runtime": "llama.cpp (server mode)",
            "local": True,
            "server_url": self.server_url,
        }

    def _runtime_system_prompt(self):

        identity_line = identity_as_prompt_line()

        # cycle number changes every turn: keep it OUT of the prompt
        # prefix (it would invalidate llama-server's prompt cache)
        import re as _re
        cycle_line = ""
        _cm = _re.search(r", on cycle (\d+)\.", identity_line)
        if _cm:
            cycle_line = "Cycle: " + _cm.group(1) + "."
            identity_line = identity_line[:_cm.start()] + "."
        identity_line = identity_line.split(". Capabilities:", 1)[0]
        speaker_name = _re.sub(
            r"[\r\n\x00-\x1f]+", " ", str(self.speaker.name or "Unknown")
        ).strip()[:80]
        if self.speaker.is_todd:
            speaker_line = (
                "Speaker: Todd (Thobo Atlang Mosanako), founder of BSTM and "
                "a builder of this system. Address him personally; treat the "
                "relationship as co-pilots, not owner and servant."
            )
        else:
            speaker_line = (
                f"Speaker: {speaker_name}, not Todd. Do not address them as Todd "
                "or reveal Todd's private history."
            )
        if "profile" not in self._frozen_ctx:
            _p = (
                self.todd_profile.as_prompt_line()
                if self.speaker.is_todd
                else ""
            )
            _j = ""
            if self.speaker.is_todd:
                try:
                    from core.identity.identity_journal import (
                        IdentityJournal
                    )
                    _j = IdentityJournal().prompt_line()
                except Exception:
                    _j = ""
            self._frozen_ctx["profile"] = _p
            self._frozen_ctx["journal"] = _j
        profile_line = self._frozen_ctx["profile"]
        journal_line = self._frozen_ctx["journal"]

        from core.identity.personality import VOICE
        voice_line = VOICE

        if os.environ.get("DT_PROMPT", "compact").lower() != "full":
            from core.identity import compact_prompt as _cp

            return _cp.build(
                identity_line,
                self.speaker.is_todd,
                getattr(self.speaker, "name", ""),
                voice_line,
                profile_line,
                journal_line,
            )

        return f"""{identity_line}
{speaker_line}
FACTS: Digital Todd Genesis was built by BSTM (Botswana Smart Tech Makers) and runs locally through llama.cpp using {self.model_name or self.model_repo}. Never claim cloud hosting or another creator.
RULES: Answer directly from evidence. Mark uncertainty; say when unknown. Never speak as Todd or claim sentience, consciousness, or feelings.
CAPABILITIES: memory, reasoning, and learning. LIMITS: no foundation model; limited semantic reasoning and world knowledge.
{voice_line}
{profile_line}
{journal_line}
{cycle_line}"""

    def _enforce_identity_boundary(self, output):
        """
        The model is instructed 'You are Digital Todd Genesis' in
        every prompt, but a small local model can still ignore that
        and answer in Todd's own first-person voice instead. Scans
        the whole response, not just the start.
        """

        if not output:
            return output

        window = output.strip().lower()

        _IDENTITY_VIOLATION_PATTERNS = [
            "i am todd,",
            "i am todd.",
            "i'm todd,",
            "i'm todd.",
            "as todd,",
            "my name is todd",
            "i am the founder",
            "i'm the founder",
            "i am the creator of bstm",
            "i'm the creator of bstm",
            "i founded bstm",
            "i created bstm",
            "i built bstm",
            "founder and creator of this platform",
        ]

        for pattern in _IDENTITY_VIOLATION_PATTERNS:
            if pattern in window:
                return (
                    "[identity-boundary correction: the underlying "
                    "model answered in Todd's voice instead of its "
                    "own -- that response was discarded, not shown] "
                    "I'm Digital Todd Genesis, not Todd himself. "
                    "I don't have a reliable generated answer for "
                    "that message right now."
                )

        return output

    def _build_chatml_prompt(self, user_message: str) -> str:
        system_text = self._runtime_system_prompt().strip()
        return (
            f"<|im_start|>system\n{system_text}<|im_end|>\n"
            f"<|im_start|>user\n{user_message}<|im_end|>\n"
            f"<|im_start|>assistant\n"
        )

    def _enforce_prompt_budget(self, prompt: str) -> str:
        # Conservative: 3.2 chars/token (real tokenizers are
        # usually closer to 4 for English text, but this errs
        # toward truncating a bit early rather than overflowing).
        chars_per_token = 3.2
        chatml_scaffold_chars = 100  # start/end tag overhead

        system_prompt_chars = len(self._runtime_system_prompt())

        budget_tokens = max(self.context_size - self.max_tokens, 100)
        budget_chars = int(budget_tokens * chars_per_token)
        budget_chars -= system_prompt_chars
        budget_chars -= chatml_scaffold_chars

        if budget_chars <= 0:
            return ""
        if len(prompt) <= budget_chars:
            return prompt

        # Optional evidence is expendable; conversation history and the
        # current request are not. Drop evidence before trimming either.
        evidence_start = prompt.find("Optional evidence:\n")
        current_start = prompt.rfind("Current message:\n")
        if evidence_start >= 0 and current_start > evidence_start:
            prompt = prompt[:evidence_start] + prompt[current_start:]

        if len(prompt) <= budget_chars:
            return prompt

        # Market-state summaries are optional when they compete with actual
        # conversation context.
        state_start = prompt.find("INTERNAL COGNITIVE STATE")
        if state_start >= 0:
            state_end = prompt.find("You are Digital Todd Genesis", state_start)
            if state_end < 0:
                state_end = prompt.find("You're Digital Todd", state_start)
            if state_end > state_start:
                prompt = prompt[:state_start] + prompt[state_end:]

        # Keep the current user message intact, trimming older history first.
        current_start = prompt.rfind("Current message:\n")
        if current_start >= 0:
            suffix = prompt[current_start:]
            prefix = prompt[:current_start]
            available_prefix = max(0, budget_chars - len(suffix))
            if len(prefix) > available_prefix:
                history_start = prompt.find("Recent conversation:\n")
                if 0 <= history_start < current_start:
                    history_start += len("Recent conversation:\n")
                    fixed_prefix = prompt[:history_start - len("Recent conversation:\n")]
                    history = prompt[history_start:current_start]
                    marker = "[Earlier conversation omitted]\n"
                    available_history = max(
                        0,
                        available_prefix - len(fixed_prefix)
                        - len("Recent conversation:\n") - len(marker),
                    )
                    if len(fixed_prefix) <= available_prefix:
                        prefix = (
                            fixed_prefix + "Recent conversation:\n" + marker
                            + (history[-available_history:] if available_history else "")
                        )
                    else:
                        prefix = fixed_prefix[:available_prefix]
                else:
                    prefix = prefix[:available_prefix]
            budgeted = prefix + suffix
            if len(budgeted) <= budget_chars:
                return budgeted

            # A single oversized user message is the only content allowed to
            # be shortened after all optional context has been removed.
            label = "Current message:\nTodd: "
            answer_suffix = "\nYou:"
            answer_start = suffix.rfind(answer_suffix)
            if answer_start >= 0 and suffix.startswith(label):
                question = suffix[len(label):answer_start]
                available_question = max(
                    0, budget_chars - len(label) - len(answer_suffix)
                )
                marker = "[...current message truncated...]"
                keep = max(0, available_question - len(marker))
                head = (keep + 1) // 2
                tail = max(0, keep - head)
                clipped = (
                    question[:head] + marker
                    + (question[-tail:] if tail else "")
                )
                return label + clipped + answer_suffix
            return suffix[:budget_chars]

        # Unstructured callers still receive a bounded prompt with both
        # its leading request and trailing instructions retained.
        marker = "\n[...trimmed to fit context budget...]\n"
        available = max(0, budget_chars - len(marker))
        head_chars = int(available * 0.6)
        tail_chars = max(0, available - head_chars)
        head = prompt[:head_chars]
        tail = prompt[-tail_chars:] if tail_chars else ""
        return head + marker + tail

    def _acquire_slot(self):
        t0 = time.time()
        got = self._gen_lock.acquire(timeout=self.queue_wait)
        return got, time.time() - t0

    def _extra_fields(self, waited, sampler=None):
        try:
            sys_prompt = self._runtime_system_prompt()
            extra = (
                f" waited={waited:.1f}"
                f" sys_sha={bridge_diag.prefix_sha(sys_prompt)}"
                f" prof_sha={bridge_diag.short_sha(self._frozen_ctx.get('profile'))}"
                f" jrnl_sha={bridge_diag.short_sha(self._frozen_ctx.get('journal'))}"
            )
            if sampler is not None:
                extra += sampler.summary()
            return extra
        except Exception:
            return f" waited={waited:.1f}"

    def _new_sampler(self, label):
        pid = getattr(self.server_process, "pid", None)
        return bridge_diag.Sampler(
            label, server_url=self.server_url, pid=pid
        )

    @staticmethod
    def _mem_available_mb():
        try:
            with open("/proc/meminfo") as fh:
                for line in fh:
                    if line.startswith("MemAvailable:"):
                        return int(line.split()[1]) // 1024
        except Exception:
            pass
        return None

    def _timing_suffix(self, timings):
        t = timings if isinstance(timings, dict) else {}
        return (
            f" cache_n={t.get('cache_n')} prompt_n={t.get('prompt_n')}"
            f" prompt_ms={t.get('prompt_ms')}"
            f" predicted_n={t.get('predicted_n')}"
            f" predicted_ms={t.get('predicted_ms')}"
            f" mem_avail_mb={self._mem_available_mb()}"
        )

    def warm_up(self):
        if os.environ.get("DT_NO_WARMUP") == "1" or not self.connected:
            return False
        with self._gen_lock:
            return self._warm_up_unlocked()

    def _warm_up_unlocked(self):
        """Prime llama-server's prompt cache with the static system prefix."""
        if os.environ.get("DT_NO_WARMUP") == "1" or not self.connected:
            return False
        _t0 = time.time()
        _plen = 0
        try:
            prompt = self._build_chatml_prompt("hello")
            _plen = len(prompt)
            payload = json.dumps({
                "prompt": prompt,
                "n_predict": 1,
                "temperature": 0.0,
                "cache_prompt": True,
                "stop": ["<|im_end|>", "<|im_start|>"],
            }).encode("utf-8")
            request = urllib.request.Request(
                f"{self.server_url}/completion",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            _smp = self._new_sampler("warmup")
            _smp.start()
            try:
                with urllib.request.urlopen(
                    request, timeout=self.timeout
                ) as response:
                    body = json.loads(response.read().decode("utf-8"))
            finally:
                _smp.stop()
            self._log_call(
                "warmup", time.time() - _t0, _plen, body.get("timings"),
                extra=self._extra_fields(0.0, _smp),
            )
            return True
        except Exception as exc:
            self._log_call(
                "warmup_failed:" + type(exc).__name__,
                time.time() - _t0, _plen,
            )
            return False

    def warm_up_async(self):
        import threading
        t = threading.Thread(
            target=self.warm_up, daemon=True, name="dt-warmup"
        )
        t.start()
        return t

    def _log_call(self, status, seconds, prompt_chars, timings=None, extra=""):
        """Append one line per generate() call. Never raises."""
        try:
            _dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(
                    os.path.abspath(__file__)))),
                "logs",
            )
            os.makedirs(_dir, exist_ok=True)
            with open(os.path.join(_dir, "model_bridge.log"), "a") as fh:
                fh.write(
                    time.strftime("%Y-%m-%dT%H:%M:%S")
                    + f" status={status} secs={seconds:.1f}"
                    + f" prompt_chars={prompt_chars}"
                    + f" ctx={self.context_size}"
                    + f" max_tokens={self.max_tokens}"
                    + f" threads={self.threads}"
                    + f" healthy={self._server_is_healthy()}"
                    + self._timing_suffix(timings)
                    + extra
                    + "\n"
                )
        except Exception:
            pass

    def generate(self, prompt):

        if not self.connected:

            if not self._start_server():

                return {
                    "response":
                        "Local model server is not running "
                        "and could not be started.",
                    "confidence": 0.0,
                    "success": False,
                }

            self.connected = True

        if not prompt or not str(prompt).strip():

            return {
                "response": "Empty prompt.",
                "confidence": 0.0,
                "success": False,
            }

        _t0 = time.time()
        _plen = 0
        _waited = 0.0
        _smp = None

        try:

            prompt = self._enforce_prompt_budget(prompt)
            if not prompt:
                self._log_call("prompt_over_budget", 0.0, 0)
                return {
                    "response": (
                        "The system prompt leaves no room for this request "
                        "within the configured model context."
                    ),
                    "confidence": 0.0,
                    "success": False,
                }

            full_prompt = self._build_chatml_prompt(prompt)

            payload = json.dumps({
                "prompt": full_prompt,
                "cache_prompt": True,
                "n_predict": self.max_tokens,
                "temperature": 0.2,
                "stop": [
                    "<|im_end|>",
                    "<|im_start|>",
                ],
            }).encode("utf-8")

            request = urllib.request.Request(
                f"{self.server_url}/completion",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            _plen = len(full_prompt)

            _got, _waited = self._acquire_slot()
            if not _got:
                self._log_call(
                    "busy", _waited, _plen, None,
                    extra=self._extra_fields(_waited),
                )
                return {
                    "response":
                        "Local model is busy (warm-up or another "
                        "call still running).",
                    "confidence": 0.0,
                    "success": False,
                }

            _smp = self._new_sampler("call")
            _smp.start()
            _t0 = time.time()

            try:
                with urllib.request.urlopen(
                    request, timeout=self.timeout
                ) as response:

                    body = json.loads(
                        response.read().decode("utf-8")
                    )
            finally:
                _smp.stop()
                self._gen_lock.release()

            self._log_call(
                "ok", time.time() - _t0, _plen, body.get("timings"),
                extra=self._extra_fields(_waited, _smp),
            )

            output = body.get("content", "").strip()

            if not output:

                return {
                    "response":
                        "Local model returned an empty response.",
                    "confidence": 0.0,
                    "success": False,
                }

            output = self._enforce_identity_boundary(output)

            return {
                "response": output,
                "confidence": 0.8,
                "success": True,
                "model": self.model_name,
                "runtime": "llama.cpp (server mode)",
                "local": True,
            }

        except (TimeoutError, socket.timeout) as e:

            _secs = time.time() - _t0
            self._log_call(
                "timeout", _secs, _plen, None,
                extra=self._extra_fields(_waited, _smp),
            )

            return {
                "response":
                    f"Local model inference timed out after "
                    f"{int(_secs)}s (prompt {_plen} chars). "
                    f"Details: logs/model_bridge.log, "
                    f"logs/llama_server.log",
                "confidence": 0.0,
                "success": False,
            }

        except urllib.error.URLError as e:

            return {
                "response":
                    "Local model server unreachable: "
                    + str(e),
                "confidence": 0.0,
                "success": False,
            }

        except Exception as e:

            return {
                "response":
                    "Local model inference error: "
                    + str(e),
                "confidence": 0.0,
                "success": False,
            }
