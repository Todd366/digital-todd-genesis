#!/usr/bin/env python3
"""
tools/latency_probe.py -- measure where model time goes (roadmap P1-1 / bug B8).

Starts llama-server exactly like the bridge, then sends three different Todd
prompts that share the same static system prefix. For each call prints wall
seconds and the server's own timings (cache_n = prompt tokens reused from the
cache, prompt_n = tokens actually processed). Also prints memory and the
biggest processes before/after. Read-only except for logs/probe_server.log.

Usage (repo root):  python3 tools/latency_probe.py            # real run
                    python3 tools/latency_probe.py --dry      # prompt sizes only
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
PORT = 8090
MESSAGES = ["what is BSTM-X and what does it analyse",
            "summarise the last decision I logged",
            "how should we test the model speed on this phone"]


def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True,
                              timeout=20).stdout.strip()
    except Exception as exc:
        return f"(unavailable: {exc})"


def snapshot(tag):
    print(f"--- memory + biggest processes ({tag})")
    print(sh("free -m | head -2"))
    print(sh("ps -eo pid,rss,comm 2>/dev/null | sort -k2 -nr | head -6"
             " || ps aux | head -6"))


def health():
    try:
        with urllib.request.urlopen(
                f"http://127.0.0.1:{PORT}/health", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    from core.intelligence.model_bridge import ModelBridge
    mb = ModelBridge()
    mb.set_speaker("Todd", True)
    path = mb._find_local_model_file()
    prompts = [mb._build_chatml_prompt(mb._enforce_prompt_budget(m))
               for m in MESSAGES]
    sizes = [len(p) for p in prompts]
    prefix = len(os.path.commonprefix(prompts))
    print(f"model: {path}")
    print(f"prompt chars: {sizes} | shared prefix chars: {prefix}")
    if "--dry" in sys.argv:
        return 0
    if not path:
        print("ABORT: model file not found"); return 1

    sh("pkill llama-server"); time.sleep(5)
    snapshot("before")
    os.makedirs(os.path.join(REPO, "logs"), exist_ok=True)
    log = open(os.path.join(REPO, "logs", "probe_server.log"), "ab")
    cmd = ["llama-server", "-m", path, "-c", str(mb.context_size),
           "-t", str(mb.threads), "-np", "1", "--port", str(PORT)]
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=log, stderr=log)
    try:
        while time.time() - t0 < 300 and not health():
            time.sleep(2)
        if not health():
            print("ABORT: server not healthy after 300 s (see logs/probe_server.log)")
            return 1
        print(f"server ready after {time.time() - t0:.1f} s")
        print("call | wall_s | cache_n | prompt_n | prompt_ms | predicted_n | predicted_ms")
        for i, p in enumerate(prompts, 1):
            body = json.dumps({"prompt": p, "n_predict": 24,
                               "temperature": 0.2, "cache_prompt": True,
                               "stop": ["<|im_end|>"]}).encode()
            req = urllib.request.Request(
                f"http://127.0.0.1:{PORT}/completion", data=body,
                headers={"Content-Type": "application/json"})
            s = time.time()
            try:
                with urllib.request.urlopen(req, timeout=900) as r:
                    d = json.loads(r.read().decode())
            except Exception as exc:
                print(f"{i} | FAILED after {time.time() - s:.1f}s: {exc}")
                break
            t = d.get("timings", {})
            print(f"{i} | {time.time() - s:6.1f} | {t.get('cache_n')} | "
                  f"{t.get('prompt_n')} | {t.get('prompt_ms')} | "
                  f"{t.get('predicted_n')} | {t.get('predicted_ms')}")
        snapshot("after")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except Exception:
            proc.kill()
    return 0


if __name__ == "__main__":
    sys.exit(main())
