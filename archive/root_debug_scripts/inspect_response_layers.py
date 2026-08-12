import inspect

from core.communication.response_intelligence import ResponseIntelligence
from core.conversation.response_synthesizer import ResponseSynthesizer
from core.communication.language_engine import LanguageEngine

print("="*70)
print("RESPONSE PIPELINE INSPECTION")
print("="*70)

for cls, method in [
    (ResponseIntelligence, "generate"),
    (ResponseSynthesizer, "synthesize"),
    (LanguageEngine, "format"),
]:

    print("\n" + "-"*60)
    print(cls.__name__, ".", method)
    print("-"*60)

    try:
        print(inspect.getsource(getattr(cls, method)))
    except Exception as e:
        print("ERROR:", e)

print("\nDONE")
