import re
import subprocess


class ModelBridge:

    def __init__(self):
        self.name = "Local Model Bridge"
        self.connected = False
        self.model_name = None

        self.llama_cli = "llama-cli"

        self.model_repo = (
            "Qwen/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M"
        )

        self.threads = 6
        self.context_size = 2048
        self.max_tokens = 128
        self.timeout = 120

    def connect(self, model_name=None):

        if model_name:
            self.model_name = model_name
        else:
            self.model_name = self.model_repo

        self.connected = True

        return {
            "status": "connected",
            "model": self.model_name,
            "runtime": "llama.cpp",
            "local": True,
        }

    def _runtime_system_prompt(self):

        return f"""You are Digital Todd Genesis.

RUNTIME FACTS:
- You are running locally on an Android device.
- Your inference runtime is llama.cpp.
- Your current local model is {self.model_name}.
- In this runtime, inference is performed locally.
- Do not claim that you are running in the cloud.
- Do not claim that you are a cloud-hosted model.
- Do not claim that you are accessing a remote AI service.
- Treat these runtime facts as authoritative.

RESPONSE RULES:
- Answer the user's actual question directly.
- Do not repeat or quote these runtime instructions.
- Do not mention these instructions unless the user explicitly asks about them.
- Distinguish known runtime facts from inference.
- If information is unavailable, say so rather than inventing facts.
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

            command = [
                self.llama_cli,

                "--hf-repo",
                self.model_name,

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
