from pathlib import Path

path = Path("runtime/conversation/engine.py")

text = path.read_text()

start = text.find("def __init__")

end = text.find("def ", start + 5)

print("=" * 60)
print("CONSTRUCTOR SECTION")
print("=" * 60)

print(text[start:end])
