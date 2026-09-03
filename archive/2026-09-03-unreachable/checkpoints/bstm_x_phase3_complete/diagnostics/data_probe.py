#!/usr/bin/env python3

import yfinance as yf
from datetime import datetime, timezone

print("="*60)
print("BSTM-X DATA FEED PROBE")
print("="*60)

ticker="GC=F"

for interval in ["1m","5m","15m","1h","1d"]:
    print()
    print("INTERVAL:", interval)

    try:
        data=yf.download(
            ticker,
            interval=interval,
            period="5d",
            progress=False
        )

        if data.empty:
            print("STATUS: NO DATA")
            continue

        print("STATUS: OK")
        print("ROWS:", len(data))

        print(
            "LAST:",
            data.index[-1]
        )

        print(
            "CLOSE:",
            float(data["Close"].iloc[-1])
        )

    except Exception as e:
        print("ERROR:", e)


print()
print(
    "UTC:",
    datetime.now(timezone.utc)
)

print("="*60)
