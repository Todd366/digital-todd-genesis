from digital_todd.core.digital_todd import DigitalTodd


def main():

    digital_todd = DigitalTodd(
        ticker="GC=F",
    )

    print("=" * 70)
    print("DIGITAL TODD")
    print("=" * 70)

    print()
    print("IDENTITY")
    print(digital_todd.identity())

    print()
    print("CAPABILITIES")
    print(digital_todd.capabilities())

    print()
    print("TEST 1 — TRADING")
    print(
        digital_todd.ask(
            "What's happening with gold?"
        )["response"]
    )

    print()
    print("TEST 2 — MEMORY")
    print(
        digital_todd.ask(
            "What do you remember?"
        )["response"]
    )

    print()
    print("TEST 3 — LEARNING")
    print(
        digital_todd.ask(
            "I want you to learn how I make decisions."
        )["response"]
    )

    print()
    print("MEMORY SUMMARY")
    print(
        digital_todd.memory.summary()
    )

    print()
    print("STORAGE FILES")
    print(
        digital_todd.storage.list_files()
    )

    print()
    print("=" * 70)
    print("DIGITAL TODD PERSISTENCE TEST COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    main()
