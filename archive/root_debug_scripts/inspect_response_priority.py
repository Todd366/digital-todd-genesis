from pathlib import Path
import inspect

from runtime.conversation.engine import ConversationEngine
from core.communication.response_intelligence import ResponseIntelligence
from core.conversation.response_synthesizer import ResponseSynthesizer


print("=" * 70)
print("DIGITAL TODD RESPONSE PRIORITY AUDIT")
print("=" * 70)


print("\nConversationEngine.cognitive_response")
print(inspect.getsource(ConversationEngine.cognitive_response))


print("\nResponseIntelligence.generate")
print(inspect.getsource(ResponseIntelligence.generate))


print("\nResponseSynthesizer.synthesize")
print(inspect.getsource(ResponseSynthesizer.synthesize))
