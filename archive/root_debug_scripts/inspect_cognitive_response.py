from pathlib import Path

path = Path("runtime/conversation/engine.py")

text = path.read_text()

start = text.find("def cognitive_response")

end = text.find("def remember_conversation")

print("=" * 70)
print("CURRENT COGNITIVE RESPONSE FLOW")
print("=" * 70)

print(text[start:end])
