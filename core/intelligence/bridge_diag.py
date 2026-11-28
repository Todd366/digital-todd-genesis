"""
core/intelligence/bridge_diag.py -- evidence collector for local-model latency (roadmap B8).

Everything here is best-effort and read-only: no function raises, every unreadable
source simply yields None. Nothing here changes behaviour; it records what the phone
was doing while llama-server worked, so a stall can be explained instead of guessed.

A Sampler runs beside one model request and writes lines to logs/model_diag.log:
  load1, mem_avail_mb, swap_free_mb, memory pressure (PSI), llama-server CPU ticks,
  major/minor page faults, RSS, thermal max, cpu freq, and the /slots state.
Reading the result:
  high majflt delta + low llama_cpu_pct  -> memory thrash (weights re-read from storage)
  low majflt + low llama_cpu_pct         -> CPU starvation (scheduler / other processes)
  high llama_cpu_pct but slow            -> frequency / thermal throttling (see temp, cpu_khz)
"""
import glob
import hashlib
import json
import os
import re
import threading
import time
import urllib.request

_CLK_TCK = 100
try:
    _CLK_TCK = os.sysconf("SC_CLK_TCK")
except Exception:
    pass

_CYCLE_TAIL = re.compile(r"\n*Cycle: \d+\.\s*$")


def log_dir():
    d = os.environ.get("DT_LOG_DIR")
    if not d:
        d = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(
                os.path.abspath(__file__)))),
            "logs",
        )
    return d


def enabled():
    return os.environ.get("DT_NO_DIAG") != "1"


def prefix_sha(system_prompt):
    """Short hash of the system prompt without its per-turn cycle tail."""
    try:
        text = _CYCLE_TAIL.sub("", system_prompt or "")
        return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]
    except Exception:
        return None


def short_sha(text):
    try:
        return hashlib.sha1((text or "").encode("utf-8")).hexdigest()[:8]
    except Exception:
        return None


def parse_meminfo(text):
    out = {}
    for line in (text or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].endswith(":"):
            try:
                out[parts[0][:-1]] = int(parts[1]) // 1024
            except ValueError:
                pass
    return out


def _read(path, limit=65536):
    try:
        with open(path, "r") as fh:
            return fh.read(limit)
    except Exception:
        return None


def read_meminfo():
    return parse_meminfo(_read("/proc/meminfo"))


def read_load1():
    t = _read("/proc/loadavg")
    try:
        return float(t.split()[0])
    except Exception:
        return None


def read_psi_memory():
    """avg10 of 'some' memory stall, or None when /proc/pressure is not readable."""
    t = _read("/proc/pressure/memory")
    try:
        for line in t.splitlines():
            if line.startswith("some"):
                for kv in line.split():
                    if kv.startswith("avg10="):
                        return float(kv.split("=", 1)[1])
    except Exception:
        pass
    return None


def read_thermal_max_c():
    best = None
    for p in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        t = _read(p, 32)
        try:
            v = float(t.strip())
            v = v / 1000.0 if v > 1000 else v
            if 0 < v < 150 and (best is None or v > best):
                best = v
        except Exception:
            pass
    return best


def read_cpu_khz():
    out = []
    for p in sorted(glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq")):
        t = _read(p, 32)
        try:
            out.append(int(t.strip()))
        except Exception:
            out.append(None)
    return out


def find_pid(name=b"llama-server"):
    for p in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            with open(p, "rb") as fh:
                if name in fh.read(512):
                    return int(p.split("/")[2])
        except Exception:
            continue
    return None


def read_proc_stat(pid):
    """majflt, minflt, cpu ticks (utime+stime), rss_mb for one pid."""
    t = _read("/proc/%s/stat" % pid, 4096) if pid else None
    if not t:
        return None
    try:
        rest = t[t.rindex(")") + 2:].split()
        # rest[0] is field 3 (state); minflt=field 10, majflt=12, utime=14, stime=15, rss=24
        minflt, majflt = int(rest[7]), int(rest[9])
        ticks = int(rest[11]) + int(rest[12])
        rss_pages = int(rest[21])
        return {
            "minflt": minflt, "majflt": majflt, "ticks": ticks,
            "rss_mb": rss_pages * 4096 // (1024 * 1024),
        }
    except Exception:
        return None


def read_slots(server_url, timeout=2.0):
    """Compact /slots state; the failure itself is evidence."""
    if not server_url:
        return None
    try:
        with urllib.request.urlopen(server_url + "/slots", timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        s = data[0] if isinstance(data, list) and data else {}
        nt = s.get("next_token")
        nt = nt[0] if isinstance(nt, list) and nt else (nt or {})
        return "processing=%s id_task=%s n_decoded=%s" % (
            s.get("is_processing"), s.get("id_task"), nt.get("n_decoded"))
    except Exception as exc:
        return "slots_unavailable:" + type(exc).__name__


def snapshot(pid=None, server_url=None, with_slots=False):
    mem = read_meminfo()
    snap = {
        "load1": read_load1(),
        "mem_avail_mb": mem.get("MemAvailable"),
        "swap_free_mb": mem.get("SwapFree"),
        "psi_mem": read_psi_memory(),
        "temp_c": read_thermal_max_c(),
        "cpu_khz": read_cpu_khz()[:8],
        "pid": pid,
        "proc": read_proc_stat(pid),
    }
    if with_slots:
        snap["slots"] = read_slots(server_url)
    return snap


def format_snapshot(snap):
    p = snap.get("proc") or {}
    parts = [
        "load1=%s" % snap.get("load1"),
        "mem_avail_mb=%s" % snap.get("mem_avail_mb"),
        "swap_free_mb=%s" % snap.get("swap_free_mb"),
        "psi_mem=%s" % snap.get("psi_mem"),
        "temp_c=%s" % snap.get("temp_c"),
        "cpu_khz=%s" % ",".join(str(x) for x in snap.get("cpu_khz") or []),
        "pid=%s" % snap.get("pid"),
        "majflt=%s" % p.get("majflt"),
        "minflt=%s" % p.get("minflt"),
        "ticks=%s" % p.get("ticks"),
        "rss_mb=%s" % p.get("rss_mb"),
    ]
    if "slots" in snap:
        parts.append("slots=[%s]" % snap["slots"])
    return " ".join(parts)


class Sampler:
    """Samples system state while one model request is in flight."""

    def __init__(self, label, interval=15.0, server_url=None, pid=None, enable=None):
        self.label = label
        self.interval = interval
        self.server_url = server_url
        self.pid = pid
        self.enable = enabled() if enable is None else enable
        self._stop = threading.Event()
        self._thread = None
        self._first = None
        self._last = None
        self._t0 = None
        self._min_avail = None
        self._max_load = None
        self._max_temp = None

    def _emit(self, tag, snap):
        try:
            d = log_dir()
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "model_diag.log"), "a") as fh:
                fh.write("%s label=%s %s t=%.0f %s\n" % (
                    time.strftime("%Y-%m-%dT%H:%M:%S"), self.label, tag,
                    time.time() - self._t0, format_snapshot(snap)))
        except Exception:
            pass

    def _take(self, tag, with_slots=False):
        if self.pid is None:
            self.pid = find_pid()
        snap = snapshot(self.pid, self.server_url, with_slots)
        if self._first is None:
            self._first = snap
        self._last = snap
        a, l, t = snap.get("mem_avail_mb"), snap.get("load1"), snap.get("temp_c")
        if a is not None and (self._min_avail is None or a < self._min_avail):
            self._min_avail = a
        if l is not None and (self._max_load is None or l > self._max_load):
            self._max_load = l
        if t is not None and (self._max_temp is None or t > self._max_temp):
            self._max_temp = t
        self._emit(tag, snap)

    def _run(self):
        while not self._stop.wait(self.interval):
            try:
                self._take("tick", with_slots=True)
            except Exception:
                pass

    def start(self):
        if not self.enable:
            return self
        self._t0 = time.time()
        try:
            self._take("start")
            self._thread = threading.Thread(
                target=self._run, daemon=True, name="dt-diag")
            self._thread.start()
        except Exception:
            pass
        return self

    def stop(self):
        if not self.enable or self._t0 is None:
            return self
        self._stop.set()
        try:
            if self._thread:
                self._thread.join(2)
            self._take("stop", with_slots=True)
        except Exception:
            pass
        return self

    def summary(self):
        """Compact key=value fields for the main model_bridge.log line."""
        if not self.enable or self._first is None or self._last is None:
            return ""
        elapsed = max(time.time() - self._t0, 0.001)
        f, l = self._first.get("proc") or {}, self._last.get("proc") or {}
        majflt = ticks_pct = None
        if f and l:
            majflt = l["majflt"] - f["majflt"]
            ticks_pct = round(
                100.0 * (l["ticks"] - f["ticks"]) / _CLK_TCK / elapsed)
        return (" majflt_delta=%s llama_cpu_pct=%s min_avail_mb=%s"
                " max_load1=%s max_temp_c=%s" % (
                    majflt, ticks_pct, self._min_avail,
                    self._max_load, self._max_temp))
