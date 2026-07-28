from runtime.conversation.engine import (
    ConversationEngine
)


def main():

    engine = ConversationEngine()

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

            message = input(
                "TODD: "
            ).strip()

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
