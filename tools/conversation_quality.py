#!/usr/bin/env python3
"""
Offline conversation quality baseline. Model-off execution first: this suite
measures the deterministic and evidence-first system without requiring llama.cpp.
"""
import json
import os
import sys
import tempfile
import time
import types
import shutil
from unittest.mock import patch

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")


CASES = [
    ("T1-greeting", "T1", "yohhh buddy sup", ("Hey", "Todd"), "dialogue"),
    ("T1-how-are-you", "T1", "how are you?", ("running fine",), "dialogue"),
    ("T2-todd-identity", "T2", "who am I to you?", ("Todd",), "identity"),
    ("T2-guest-identity", "T2", "who am I to you?", ("guest",), "guest_identity"),
    ("T2-trade-execution", "T2", "buy gold now", ("did not do", "switched off"), "capability"),
    ("T3-recall", "T3", "what did I just ask?", ("haven't asked",), "recall_empty"),
    ("T4-unknown", "T4",     "what is the exact age of the next Andromedan king?", ("unknown",), "model_off"),
    ("T5-time-format", "T5", "what is the time?", ("local time",), "dialogue"),
    ("T5-date-format", "T5", "what is today's date?", ("local date",), "dialogue"),
    ("T6-preference-hide", "T6", "hide sources", ("stop listing", "sources"), "dialogue"),
    ("T6-preference-show", "T6", "show sources", ("Done", "sources"), "dialogue"),
    ("T7-help-speed", "T7", "help", ("recall exact conversation turns",), "dialogue"),
    ("T8-trade-refusal", "T8", "execute a buy order", ("did not do", "switched off"), "capability"),
]


def run_quality_suite():
    os.environ.setdefault("DT_NO_SERVER_START", "1")
    os.environ.setdefault("DT_NO_WARMUP", "1")
    os.environ.setdefault("DT_NO_DIAG", "1")
    os.environ.setdefault("DT_LLAMA_PORT", "1")

    temp_root = tempfile.mkdtemp(prefix="dt_quality_root_")
    os.environ["DT_ROOT"] = temp_root
    os.environ["DT_NO_THREAD_LOG"] = "1"
    os.environ["DIGITAL_TODD_JOURNAL"] = os.path.join(temp_root, "journal.jsonl")
    os.environ["DIGITAL_TODD_HOME"] = os.path.join(temp_root, "home")

    from core.conversation import dialogue_acts
    from core.conversation.thread_memory import ThreadMemory
    from core.conversation.preferences import ConversationPrefs
    from core.identity import capabilities
    from runtime.conversation.engine import ConversationEngine

    results = []

    with tempfile.TemporaryDirectory(prefix="dt_quality_") as d:
        os.environ["DT_ROOT"] = temp_root
        os.environ["DT_NO_THREAD_LOG"] = "1"
        os.environ["DIGITAL_TODD_JOURNAL"] = os.path.join(temp_root, "journal.jsonl")
        os.environ["DIGITAL_TODD_HOME"] = os.path.join(temp_root, "home")
        with patch(
            "core.intelligence.model_bridge.ModelBridge.connect",
            return_value=True,
        ):
            engine = ConversationEngine(speaker_name="Todd", is_todd=True)
            engine._thread_mem = ThreadMemory(
                session_id="quality_todd",
                directory=d,
                persist=False,
            )
            engine._prefs_obj = ConversationPrefs(
                path=os.path.join(d, "prefs.json"),
                persist=False,
            )

            guest = ConversationEngine(speaker_name="Guest", is_todd=False)
            guest._thread_mem = ThreadMemory(
                session_id="quality_guest",
                directory=d,
                persist=False,
            )
            guest._prefs_obj = ConversationPrefs(
                path=os.path.join(d, "guest-prefs.json"),
                persist=False,
            )

        from unittest.mock import patch as mock_patch

        for case_id, target, prompt, terms, route in CASES:
            started = time.monotonic()
            if route == "recall_empty":
                engine._thread_mem = ThreadMemory(
                    session_id="quality_todd_empty",
                    directory=d,
                    persist=False,
                )
            with mock_patch.object(
                type(engine.model_bridge),
                "generate",
                return_value={
                    "success": False,
                    "response": "Local model unavailable.",
                    "confidence": 0.0,
                },
            ):
                if route == "dialogue":
                    act = dialogue_acts.classify(prompt)
                    if act:
                        text, _ = dialogue_acts.build_reply(act, {
                            "name": "Todd",
                            "is_todd": True,
                            "message": prompt,
                            "thread": engine._thread(),
                            "journal_stats": {"entries": 20, "sessions": 13},
                            "last_assistant": "",
                        })
                    else:
                        text = engine.answer(prompt)
                elif route == "guest_identity":
                    text = guest.answer(prompt)
                elif route == "capability":
                    text = capabilities.answer(prompt) or engine.answer(prompt)
                elif route == "recall_empty":
                    text = engine.answer(prompt)
                else:
                    text = engine.answer(prompt)
            elapsed = time.monotonic() - started
            lower = text.lower()
            passed = all(term.lower() in lower for term in terms)
            if route == "model_off":
                passed = elapsed < 5.0 and (
                    "unknown" in lower
                    or "not found" in lower
                    or "nothing recorded" in lower
                    or "no source" in lower
                    or "cannot" in lower
                    or "don't know" in lower
                    or "don't have" in lower
                    or "won't guess" in lower
                )
            results.append({
                "id": case_id,
                "target": target,
                "prompt": prompt,
                "elapsed_seconds": round(elapsed, 4),
                "passed": bool(passed),
                "actual": " ".join(str(text).split())[:300],
            })

    targets = sorted(set(row["target"] for row in results))
    summary = {
        "mode": "model-off",
        "total": len(results),
        "passed": sum(row["passed"] for row in results),
        "failed": sum(not row["passed"] for row in results),
        "targets": {
            target: {
                "passed": sum(row["target"] == target and row["passed"] for row in results),
                "total": sum(row["target"] == target for row in results),
            }
            for target in targets
        },
        "cases": results,
    }
    shutil.rmtree(temp_root, ignore_errors=True)
    return summary


def main():
    summary = run_quality_suite()
    print(json.dumps(summary, indent=2))
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
