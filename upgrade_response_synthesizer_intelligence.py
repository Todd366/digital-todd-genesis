from pathlib import Path
import shutil

path = Path("core/conversation/response_synthesizer.py")

backup = path.with_suffix(".py.backup.intelligence")

shutil.copy(path, backup)

print("[BACKUP]", backup)

text = path.read_text()


insert = '''

        # -----------------------------
        # IDENTITY EXTENDED
        # -----------------------------

        if (
            "who is digital todd" in text
            or "what is digital todd" in text
            or "tell me about digital todd" in text
        ):

            return (
                "I'm Digital Todd Genesis. "
                "I'm the cognitive system you are building. "
                "My architecture contains memory, "
                "knowledge representation, reasoning, "
                "learning, reflection, and adaptive processing. "
                "I am currently developing through our interactions."
            )


        # -----------------------------
        # LEARNING STATEMENTS
        # -----------------------------

        if (
            "todd is " in text
            or "my name is " in text
            or "remember that" in text
            or "i want you to know" in text
        ):

            return (
                "I understand. "
                "I have identified this as information "
                "you are teaching me. "
                "I will process it through my memory "
                "and knowledge systems."
            )

'''

marker = "        # -----------------------------\n        # UNKNOWN"

if insert not in text:

    text = text.replace(
        marker,
        insert + marker
    )

    path.write_text(text)

    print("[PATCH] Added conversational intelligence rules")

else:
    print("[INFO] Already patched")

print("[DONE]")
