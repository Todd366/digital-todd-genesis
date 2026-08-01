#!/usr/bin/env python3
import socket
import shutil
import os
from pathlib import Path
from datetime import datetime,timezone

print("="*60)
print("BSTM-X HEALTH CHECK")
print("="*60)

def ok(name,state):
    print(f"{name:<20} {state}")

ok("Python","OK")

try:
    socket.create_connection(("8.8.8.8",53),2)
    ok("Internet","OK")
except:
    ok("Internet","FAILED")

ok("Disk","OK" if shutil.disk_usage(".").free>100*1024*1024 else "LOW")

ok("Cache","OK" if Path("cache").exists() else "MISSING")

try:
    import yfinance
    ok("yfinance","OK")
except:
    ok("yfinance","MISSING")

try:
    import curl_cffi
    ok("curl_cffi","OK")
except:
    ok("curl_cffi","NOT INSTALLED")

print("UTC:",datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))
print("="*60)
