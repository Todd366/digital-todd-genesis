"""
core/intelligence/model_settings.py -- context size and reply length for the local model.

Defaults are unchanged (ctx 768, 80 tokens). Todd can raise them per run:
    DT_CTX=2048 DT_MAX_TOKENS=160 python -m interfaces.cli.digital_todd
A larger context is refused (falls back to the default) when free RAM is too low.
llama-server reads -c only at start: restart it (pkill llama-server) after changing DT_CTX.
"""
import os

DEFAULT_CTX = 768
DEFAULT_MAX_TOKENS = 80
KB_PER_TOKEN = 28          # Qwen2.5-1.5B key/value cache, INFERRED from the model shape
MARGIN_MB = 800            # RAM that must stay free on top of the cache


def kv_mb(ctx):
    return int(ctx * KB_PER_TOKEN / 1024) + 1


def _int(raw, default, lo, hi):
    try:
        return max(lo, min(hi, int(str(raw).strip())))
    except Exception:
        return default


DEFAULT_THREADS = 6
_FLAGS = ("--no-mmap", "--mlock")
_VALUED = {"-b": (32, 2048), "-ub": (32, 2048)}


def llama_extra(env=None):
    """DT_LLAMA_ARGS: a short whitelist of llama-server flags for speed experiments.

    Allowed: --no-mmap, --mlock, -b N, -ub N. Anything else is ignored (never passed on).
    Example: DT_LLAMA_ARGS="--no-mmap" python3 tools/model_speed.py
    """
    env = os.environ if env is None else env
    toks = str(env.get("DT_LLAMA_ARGS", "")).split()
    out, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t in _FLAGS and t not in out:
            out.append(t)
        elif t in _VALUED and i + 1 < len(toks):
            try:
                lo, hi = _VALUED[t]
                val = max(lo, min(hi, int(toks[i + 1])))
                if t not in out:
                    out += [t, str(val)]
                i += 1
            except ValueError:
                pass
        i += 1
    return out


def threads(env=None):
    """DT_THREADS (1-8). Default 6 is unchanged; phones with mixed fast/slow cores may read faster with 3-4."""
    env = os.environ if env is None else env
    return _int(env.get("DT_THREADS"), DEFAULT_THREADS, 1, 8)


def resolve(env=None, avail_mb=None):
    env = os.environ if env is None else env
    ctx = _int(env.get("DT_CTX"), DEFAULT_CTX, 512, 4096)
    max_tokens = _int(env.get("DT_MAX_TOKENS"), DEFAULT_MAX_TOKENS, 32, 400)
    note = ""
    if ctx > DEFAULT_CTX and avail_mb is not None and avail_mb < MARGIN_MB + kv_mb(ctx):
        note = ("DT_CTX=%d refused: only %d MB RAM available (need %d); using %d"
                % (ctx, avail_mb, MARGIN_MB + kv_mb(ctx), DEFAULT_CTX))
        ctx = DEFAULT_CTX
    max_tokens = min(max_tokens, max(ctx // 2, 32))
    return ctx, max_tokens, note
