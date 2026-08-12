from pathlib import Path

path = Path("core/intelligence/trading_intelligence.py")

path.parent.mkdir(parents=True, exist_ok=True)

if not path.exists():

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
            "signals",
            "analysis"
        ]


    def detect(self, message):

        text = message.lower()

        return any(
            domain in text
            for domain in self.domains
        )


    def respond(self, message):

        return (
            "I recognise this as a trading-related request. "
            "My trading intelligence layer is connected. "
            "I can help analyse concepts, market structure, "
            "risk management, and trading logic. "
            "For live prices or live signals, I would need "
            a connected market data source."
        )
'''
    )

    print("[CREATED] Trading Intelligence")

else:
    print("[EXISTS] Trading Intelligence")
