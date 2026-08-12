from runtime.conversation.engine import ConversationEngine


print("=" * 70)
print("DIGITAL TODD FULL COGNITIVE PIPELINE TEST")
print("=" * 70)


engine = ConversationEngine()


tests = [
    "hi buddy",
    "who is Digital Todd?",
    "Todd is Thobo Atlang Mosanako",
    "what do you know about Todd?",
    "can you analyse gold trading?"
]


for message in tests:

    print("\nINPUT:")
    print(message)

    try:

        response = engine.answer(message)

        print("\nOUTPUT:")
        print(response)

        print("\n[PASS] Message completed")

    except Exception as e:

        print("\n[FAIL]")
        print(type(e).__name__)
        print(e)


print("\n" + "=" * 70)
print("PIPELINE TEST COMPLETE")
print("=" * 70)
