from runtime.research.research_loop import (
    ResearchLoop
)


def main():

    loop = ResearchLoop()

    print()
    print(
        "╔════════════════════════════════════════════════════╗"
    )

    print(
        "║       DIGITAL TODD GENESIS v0.3                  ║"
    )

    print(
        "║       AUTONOMOUS RESEARCH MODE                   ║"
    )

    print(
        "╚════════════════════════════════════════════════════╝"
    )

    print()

    print(
        "Commands:"
    )

    print(
        "  cycle      Run autonomous research cycle"
    )

    print(
        "  teach      Give Digital Todd new information"
    )

    print(
        "  status     Show cognitive statistics"
    )

    print(
        "  beacon     Show Genesis Beacon"
    )

    print(
        "  exit       Close research mode"
    )


    while True:

        try:

            command = input(
                "\nDT-RESEARCH > "
            ).strip()

        except (
            KeyboardInterrupt,
            EOFError
        ):

            print()
            break


        if command == "cycle":

            loop.run()


        elif command == "teach":

            information = input(
                "\nTODD > "
            ).strip()

            if information:

                loop.run(
                    observation=information
                )


        elif command == "beacon":

            print()

            print(
                loop.beacon.create()
            )


        elif command == "status":

            print()

            graph_stats = loop.graph.statistics()

            print(
                "KNOWLEDGE GRAPH:",
                sum(graph_stats.values()),
                "(" + str(graph_stats) + ")"
            )

            print(
                "HYPOTHESES:",
                len(
                    loop.hypotheses.all()
                )
            )

            print(
                "CONTRADICTIONS:",
                len(
                    loop.contradictions.all()
                )
            )

            print(
                "UNCERTAINTIES:",
                len(
                    loop.uncertainty.all()
                )
            )

            print(
                "PREDICTIONS:",
                len(
                    loop.predictions.all()
                )
            )


        elif command == "exit":

            print()
            print(
                "Digital Todd research mode ending."
            )

            break


        else:

            print(
                "Unknown command."
            )


if __name__ == "__main__":

    main()
