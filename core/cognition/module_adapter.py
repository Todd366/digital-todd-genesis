from typing import Any


class CognitiveAdapter:
    """
    Universal adapter layer.

    Allows existing Digital Todd modules
    to participate in cognitive broadcast
    without changing their internals.
    """

    def __init__(self, module):
        self.module = module


    def observe(self, message, context=None):

        if hasattr(self.module, "cycle"):
            return self.module.cycle(message)

        if hasattr(self.module, "process"):
            return self.module.process(message)

        if hasattr(self.module, "evaluate"):
            try:
                return self.module.evaluate()
            except Exception:
                return self.module.evaluate(message)

        if hasattr(self.module, "generate"):
            return self.module.generate(message)

        if hasattr(self.module, "reason"):
            return self.module.reason(message)

        return {
            "status": "connected",
            "module":
                self.module.__class__.__name__
        }
