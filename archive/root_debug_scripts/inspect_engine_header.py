from pathlib import Path

path = Path("runtime/conversation/engine.py")

lines = path.read_text().splitlines()

print("=" * 60)
print("ENGINE HEADER")
print("=" * 60)

for i, line in enumerate(lines[:50], start=1):
    print(f"{i:03}: {line}")
