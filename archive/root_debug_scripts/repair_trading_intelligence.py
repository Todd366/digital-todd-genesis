from pathlib import Path
import shutil

path = Path("core/intelligence/trading_intelligence.py")

backup = path.with_suffix(".py.backup.syntax_fix")

shutil.copy(path, backup)

print("[BACKUP]", backup)


path.write_text(
'''class TradingIntelligence:

    def __init__(self):

        self.name = "Trading Intelligence"

        self.domains = [
            "gold",
            "xau",
            "xauusd",
            "market",
            "trading",
            "signal",
            "analysis",
            "entry",
            "exit"
        ]


    def detect(self, message):

        text = message.lower()

        return any(
            item in text
            for item in self.domains
        )


    def respond(self, message):

        return (
            "I recognise this as a trading request. "
            "My trading intelligence layer is connected. "
            "I can analyse trading concepts, "
            "market structure, risk management, "
            "and strategy logic. "
            "Live prices and live signals require "
            "a connected market data source."
        )
'''
)


print("[FIXED] Trading Intelligence syntax")
print("[DONE]")
