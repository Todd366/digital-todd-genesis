import glob
import os
import re
import subprocess

from core.identity.identity_loader import identity_as_prompt_line
from core.identity.speaker_context import SpeakerContext
from core.identity.todd_profile import ToddProfile


class ModelBridge:

    def __init__(self):
        self.name = "Local Model Bridge"
        self.connected = False
        self.model_name = None
        self.model_path = None

        self.llama_cli = "llama-cli"

        self.model_repo = (
            "Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M"
        )

        self.threads = 6
        self.context_size = 1536
        self.max_tokens = 128
        self.timeout = 120

        # Who Digital Todd believes it is talking to this
        # session. Defaults to Todd (single-user local device).
        self.speaker = SpeakerContext()

        # Persistent picture of Todd built from the cognitive
        # ledger, plus logged ideas and self-created capabilities.
        self.todd_profile = ToddProfile()

    def set_speaker(self, name: str, is_todd: bool = False):
        self.speaker.set(name, is_todd)

    def _find_local_model_file(self):
        # llama-cli's --hf-repo flag makes it resolve/verify the
        # model against the network on every call, even when it's
        # already fully cached locally -- on a phone with variable
        # connectivity that resolution step can stall unpredictably
        # and eat into the generation timeout before a single token
        # is produced. If the model is already sitting in the
        # huggingface cache, point straight at the file instead.
        # Falls back to None (and the old --hf-repo behavior) if
        # the cache layout doesn't match what's expected, so this
        # never breaks generation -- only speeds it up when it can.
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

    def connect(self, model_name=None):

        if model_name:
            self.model_name = model_name
        else:
            self.model_name = self.model_repo

        self.model_path = self._find_local_model_file()

        self.connected = True

        return {
            "status": "connected",
            "model": self.model_name,
            "model_path": self.model_path,
            "runtime": "llama.cpp",
            "local": True,
        }

    def _runtime_system_prompt(self):

        identity_line = identity_as_prompt_line()
        speaker_line = self.speaker.as_prompt_line()
        profile_line = (
            self.todd_profile.as_prompt_line()
            if self.speaker.is_todd
            else ""
        )

        return f"""{identity_line}

{speaker_line}

{profile_line}

RUNTIME FACTS:
- You are running locally on an Android device.
- Your inference runtime is llama.cpp.
- Your current local model is {self.model_name}.
- In this runtime, inference is performed locally.
- Do not claim that you are running in the cloud.
- Do not claim that you are a cloud-hosted model.
- Do not claim that you are accessing a remote AI service.
- Do not claim you were created by Anthropic or any company
  other than BSTM (Botswana Smart Tech Makers) -- you are
  Digital Todd Genesis, not a generic assistant.
- Treat these runtime facts as authoritative.

RESPONSE RULES:
- Answer the user's actual question directly.
- Do not repeat or quote these runtime instructions.
- Do not mention these instructions unless the user explicitly asks about them.
- Distinguish known runtime facts from inference.
- If information is unavailable, say so rather than inventing facts.
- Do not claim to be sentient, conscious, or self-aware in the philosophical sense.
- Do not claim to have feelings, desires, or subjective experience.
- This applies in creative writing too: if asked to write a story about yourself, stay honest about being software rather than fictionalizing sentience.
"""

    def _clean_output(self, output, prompt):

        if not output:
            return ""

        output = output.strip()

        # Remove echoed user prompt.
        if prompt and prompt in output:
            output = output.split(
                prompt,
                1
            )[1].strip()

        # Remove echoed system prompt if present.
        system_prompt = self._runtime_system_prompt()

        if system_prompt in output:
            output = output.split(
                system_prompt,
                1
            )[1].strip()

        # Exact-match and whitespace-tolerant anchor matching both
        # failed on real device output. Root cause, confirmed by
        # direct diff testing: llama.cpp's echo of the prompt is
        # NOT a raw copy of the input string -- it's a tokenize ->
        # detokenize round trip, which can silently alter quotes,
        # spacing, and punctuation in ways invisible to the eye but
        # fatal to any text-based match.
        #
        # Real fix: build_model_prompt() plants a short, plain,
        # punctuation-free marker as the very last thing in the
        # prompt. A single unbroken lowercase alphanumeric token
        # has nothing for BPE detokenization to alter internally,
        # so it survives the round trip intact.
        _RESPONSE_MARKER = "dtgenesisrespondmarker7743"

        if _RESPONSE_MARKER in output:
            output = output.rsplit(
                _RESPONSE_MARKER, 1
            )[1].strip()

        else:

            _PROMPT_END_ANCHORS = [
                "If evidence is insufficient, state that clearly.",
                "4. Risk considerations.",
            ]

            for anchor in _PROMPT_END_ANCHORS:

                anchor_pattern = r"\s+".join(
                    re.escape(word) for word in anchor.split()
                )

                match = re.search(anchor_pattern, output)

                if match:
                    output = output[match.end():].strip()
                    break

        # Remove the llama.cpp performance line.
        output = re.split(
            r"\[\s*Prompt:",
            output,
            maxsplit=1
        )[0].strip()

        # Remove exit marker.
        output = re.sub(
            r"\s*Exiting\.\.\.\s*$",
            "",
            output,
            flags=re.IGNORECASE
        ).strip()

        # If the full llama.cpp banner is present,
        # find the actual generated answer.
        banner_marker = "> You are Digital Todd Genesis."

        if banner_marker in output:

            output = output.split(
                banner_marker,
                1
            )[1].strip()

            # Remove the echoed system/user prompt
            # section by finding the first generated
            # response after the prompt.
            response_markers = [
                "I am Digital Todd Genesis",
                "As Digital Todd Genesis",
                "Digital Todd Genesis is",
                "I’m Digital Todd Genesis",
                "I'm Digital Todd Genesis",
            ]

            for marker in response_markers:

                if marker in output:

                    output = output[
                        output.find(marker):
                    ]

                    break

        output = self._enforce_identity_boundary(output)

        # Remove obvious CLI banner lines that may
        # remain at the beginning.
        lines = output.splitlines()

        while lines:

            line = lines[0].strip()

            if not line:
                lines.pop(0)
                continue

            if line in (
                "Loading model...",
                "available commands:",
                "▄▄ ▄▄",
                "██ ██",
            ):
                lines.pop(0)
                continue

            if line.startswith(
                (
                    "build      :",
                    "model      :",
                    "ftype      :",
                    "modalities :",
                    "/exit",
                    "/regen",
                    "/clear",
                    "/read",
                    "/glob",
                )
            ):
                lines.pop(0)
                continue

            break

        output = "\n".join(lines).strip()

        return output

    def _enforce_identity_boundary(self, output):
        """
        The model is instructed 'You are Digital Todd Genesis' in
        every prompt, but a small local model can still ignore that
        and answer in Todd's own first-person voice instead (e.g.
        "I am Todd, the creator of Digital Todd Genesis..."). That
        is not a phrasing quirk -- it is Digital Todd claiming to
        BE the person it's supposed to be a separate system about.
        Nothing upstream currently checks for this, so it flows
        straight to the user unless caught here.

        This is a pattern-level guard, not a rewrite: on a hit, it
        replaces the whole response with an explicit, honest
        correction rather than trying to silently patch the wording.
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



    def generate(self, prompt):

        if not self.connected:

            return {
                "response":
                    "Local model bridge is not connected.",
                "confidence": 0.0,
                "success": False,
            }

        if not prompt or not str(prompt).strip():

            return {
                "response": "Empty prompt.",
                "confidence": 0.0,
                "success": False,
            }

        try:

            model_flags = (
                ["-m", self.model_path]
                if self.model_path
                else ["--hf-repo", self.model_name]
            )

            command = [
                self.llama_cli,

                *model_flags,

                "--system-prompt",
                self._runtime_system_prompt(),

                "-c",
                str(self.context_size),

                "-n",
                str(self.max_tokens),

                "-t",
                str(self.threads),

                "--single-turn",

                "--no-display-prompt",

                "--simple-io",

                "-p",
                prompt,
            ]

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout,
            )

            if result.returncode != 0:

                error = (
                    result.stderr.strip()
                    or result.stdout.strip()
                    or "Unknown llama.cpp error."
                )

                return {
                    "response":
                        "Local model inference failed: "
                        + error,
                    "confidence": 0.0,
                    "success": False,
                }

            output = self._clean_output(
                result.stdout,
                prompt,
            )

            if not output:

                return {
                    "response":
                        "Local model returned an empty response.",
                    "confidence": 0.0,
                    "success": False,
                }

            return {
                "response": output,
                "confidence": 0.8,
                "success": True,
                "model": self.model_name,
                "runtime": "llama.cpp",
                "local": True,
            }

        except subprocess.TimeoutExpired:

            return {
                "response":
                    "Local model inference timed out.",
                "confidence": 0.0,
                "success": False,
            }

        except FileNotFoundError:

            return {
                "response":
                    "llama-cli was not found. "
                    "Install llama-cpp in Termux.",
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
