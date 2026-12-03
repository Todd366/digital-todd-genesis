#!/usr/bin/env python3
"""
tools/model_speed.py -- measures how fast the local model reads and writes on THIS device,
then suggests the largest context that keeps a reply under a time target. Read-only; it only
talks to the running llama-server (it starts it through the normal bridge if needed).
Usage: python3 tools/model_speed.py [--target 60]
"""
import argparse
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SIZES = (200, 700, 1400)
CHOICES = (768, 1024, 1536, 2048)


def mem_mb():
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) // 1024
    except Exception:
        pass
    return None


def measure(url, chars, n_predict=24):
    prompt = ("<|im_start|>user\n" + ("The gold market moves in cycles. " * 200)[:chars]
              + "\nSay hello.<|im_end|>\n<|im_start|>assistant\n")
    body = json.dumps({"prompt": prompt, "n_predict": n_predict, "cache_prompt": False}).encode()
    req = urllib.request.Request(url + "/completion", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        t = json.loads(r.read()).get("timings", {})
    pn, pms = t.get("prompt_n") or 0, t.get("prompt_ms") or 0
    gn, gms = t.get("predicted_n") or 0, t.get("predicted_ms") or 0
    return {"prompt_tokens": pn, "prefill_tps": (pn / (pms / 1000.0)) if pms else 0.0,
            "gen_tps": (gn / (gms / 1000.0)) if gms else 0.0}


def recommend(prefill_tps, gen_tps, max_tokens=80, target=60.0):
    best = CHOICES[0]
    for ctx in CHOICES:
        if prefill_tps and gen_tps:
            secs = (ctx - max_tokens) / prefill_tps + max_tokens / gen_tps
            if secs <= target:
                best = ctx
    return best


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=float, default=60.0)
    ap.add_argument("--url", default="")
    a = ap.parse_args(argv)
    url = a.url
    if not url:
        from core.intelligence.model_bridge import ModelBridge
        b = ModelBridge()
        b.connect()
        b._start_server()
        url = b.server_url
        print("server threads (DT_THREADS): %s" % b.threads)
        from core.intelligence import model_settings as _ms
        print("extra server flags (DT_LLAMA_ARGS): %s" % (_ms.llama_extra() or "none"))
    print("RAM available before: %s MB" % mem_mb())
    rows = []
    for size in SIZES:
        r = measure(url, size)
        rows.append(r)
        print("prompt %5d tokens: read %.1f tok/s, write %.1f tok/s" % (
            r["prompt_tokens"], r["prefill_tps"], r["gen_tps"]))
    print("RAM available after:  %s MB" % mem_mb())
    pre = min(r["prefill_tps"] for r in rows if r["prefill_tps"]) if any(
        r["prefill_tps"] for r in rows) else 0.0
    gen = min(r["gen_tps"] for r in rows if r["gen_tps"]) if any(
        r["gen_tps"] for r in rows) else 0.0
    print("RECOMMEND: DT_CTX=%d (reply under %.0f s, slowest measured rates)" % (
        recommend(pre, gen, target=a.target), a.target))
    return 0


if __name__ == "__main__":
    sys.exit(main())
