import argparse
import re

_CONTROL_CHAR_RE = re.compile(
    r'\x1b\[[0-9;]*[A-Za-z]|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]'
)


def _sanitize_input(text):
    return _CONTROL_CHAR_RE.sub('', text).strip()

from runtime.conversation.engine import (
    ConversationEngine
)


def main():

    parser = argparse.ArgumentParser(
        description="Digital Todd Genesis conversation core"
    )

    parser.add_argument(
        "--user",
        default="Todd",
        help=(
            "Name of the person talking to Digital Todd. "
            "Defaults to Todd. Pass a different name for a "
            "non-Todd session, e.g. --user Guest"
        ),
    )

    args = parser.parse_args()

    from core.identity.speaker_auth import resolve_cli_speaker
    from core.identity.identity_journal import record_session

    speaker_name, is_todd, verified = resolve_cli_speaker(args.user)

    engine = ConversationEngine(
        speaker_name=speaker_name,
        is_todd=is_todd,
    )

    record_session(is_todd, verified, "cli")

    print()
    print(
        "╔══════════════════════════════════════════════╗"
    )

    print(
        "║            DIGITAL TODD GENESIS             ║"
    )

    print(
        "║         COGNITIVE CONVERSATION CORE         ║"
    )

    print(
        "╚══════════════════════════════════════════════╝"
    )

    print()

    print(
        "Digital Todd is online."
    )

    print(
        "Talk naturally."
    )

    print(
        "Type 'exit' to close the session."
    )

    print()


    while True:

        try:

            message = _sanitize_input(
                input(
                    "TODD: "
                ).strip()
            )

        except (
            KeyboardInterrupt,
            EOFError
        ):

            print()
            print(
                "Digital Todd session ended."
            )

            break


        if not message:

            continue


        if message.lower() in {
            "exit",
            "quit",
            "goodbye",
        }:

            print()
            print(
                "DIGITAL TODD: "
                "Memory preserved. "
                "Session ending."
            )

            break


        response = engine.answer(
            message
        )

        print()

        print(
            "DIGITAL TODD:"
        )

        print(
            response
        )

        print()


if __name__ == "__main__":

    main()
