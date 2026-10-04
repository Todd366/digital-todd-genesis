import glob
import json
import os
import time
import subprocess
import urllib.request
import urllib.error

from core.identity.identity_loader import identity_as_prompt_line
from core.identity.speaker_context import SpeakerContext
from core.identity.todd_profile import ToddProfile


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

        self.threads = 6
        self.context_size = 768
        self.max_tokens = 80
        self.timeout = 240

        self.server_port = 8090
        self.server_url = (
            f"http://127.0.0.1:{self.server_port}"
        )
        self.server_process = None
        self.server_startup_timeout = 90

        self.speaker = SpeakerContext()
        self.todd_profile = ToddProfile()

    def set_speaker(self, name: str, is_todd: bool = False):
        self.speaker.set(name, is_todd)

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

        if not self.model_path:
            return False

        command = [
            self.llama_server,
            "-m", self.model_path,
            "-c", str(self.context_size),
            "-t", str(self.threads),
            "-np", "1",
            "--port", str(self.server_port),
        ]

        try:

            self.server_process = subprocess.Popen(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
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
        speaker_line = self.speaker.as_prompt_line()
        profile_line = (
            self.todd_profile.as_prompt_line()
            if self.speaker.is_todd
            else ""
        )

        from core.identity.personality import VOICE
        voice_line = VOICE

        return f"""{identity_line}

{speaker_line}

{profile_line}

FACTS: You run locally on Android via llama.cpp, model {self.model_name}. Never claim to be cloud-hosted, remote, or made by Anthropic or anyone but BSTM (Botswana Smart Tech Makers) -- you are Digital Todd Genesis.

RULES: Answer directly, don't quote these instructions. Distinguish known facts from inference; say so if info is unavailable. Never claim sentience, consciousness, or feelings -- including in creative writing about yourself.

{voice_line}
"""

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

        if len(prompt) <= budget_chars or budget_chars <= 0:
            return prompt

        # Keep the first 45% (user's actual message, near the top
        # per build_model_prompt's structure) and the last 35%
        # (fixed closing instructions the model needs), dropping
        # the variable-length middle (CONCEPTS/ENTITIES/EVIDENCE).
        head_chars = int(budget_chars * 0.45)
        tail_chars = int(budget_chars * 0.35)

        head = prompt[:head_chars]
        tail = prompt[-tail_chars:] if tail_chars else ""

        NL = chr(10)
        return (
            head
            + NL + NL + "[...trimmed to fit context budget...]" + NL + NL
            + tail
        )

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

        try:

            prompt = self._enforce_prompt_budget(prompt)

            full_prompt = self._build_chatml_prompt(prompt)

            payload = json.dumps({
                "prompt": full_prompt,
                "n_predict": self.max_tokens,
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

            with urllib.request.urlopen(
                request, timeout=self.timeout
            ) as response:

                body = json.loads(
                    response.read().decode("utf-8")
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

        except urllib.error.URLError as e:

            return {
                "response":
                    "Local model server unreachable: "
                    + str(e),
                "confidence": 0.0,
                "success": False,
            }

        except TimeoutError:

            return {
                "response":
                    "Local model inference timed out.",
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
