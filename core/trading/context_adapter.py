"""
core/trading/context_adapter.py

Converts the flat dict returned by DigitalToddTradingEngine.analyse()
(the live BSTM-X pipeline) into a TradingAnalysisContext that the
DigitalToddTradingIntelligence / TradingConversation /
DigitalToddConversationEngine stack can reason over.

This is additive only. It does not modify the BSTM-X engine, the
decision engine, or the trade plan engine. It reads their output.
"""

from __future__ import annotations

from typing import Any, Dict

from core.trading.analysis_types import (
    TradingAnalysisContext,
    ModuleFinding,
)


def _pick_reference_timeframe(round_one: Dict[str, Any]) -> str | None:
    for tf in ("M15", "H1", "H4", "D1", "M1"):
        if tf in round_one:
            return tf
    if round_one:
        return next(iter(round_one))
    return None


def _finding_from_insight(module_name: str, insight: Dict[str, Any]) -> ModuleFinding:
    conclusion = insight.get("conclusion", "") if isinstance(insight, dict) else str(insight)
    confidence_raw = insight.get("confidence", 0) if isinstance(insight, dict) else 0

    try:
        confidence = float(confidence_raw)
        if confidence > 1:
            confidence = confidence / 100.0
    except (TypeError, ValueError):
        confidence = 0.0

    conclusion_lower = conclusion.lower() if isinstance(conclusion, str) else ""
    if "bullish" in conclusion_lower:
        direction = "bullish"
    elif "bearish" in conclusion_lower:
        direction = "bearish"
    else:
        direction = "neutral"

    status = "ok"
    if isinstance(insight, dict) and insight.get("error"):
        status = "error"
    elif confidence == 0.0 and direction == "neutral":
        status = "insufficient_data"

    return ModuleFinding(
        module=module_name,
        status=status,
        direction=direction,
        confidence=confidence,
        summary=conclusion if isinstance(conclusion, str) else "",
        evidence=[conclusion] if conclusion else [],
        risks=[],
        data=insight if isinstance(insight, dict) else {},
    )


def build_context_from_bstm(raw: Dict[str, Any], symbol: str = "XAUUSD") -> TradingAnalysisContext:
    """
    raw: the dict returned by DigitalToddTradingEngine.analyse()
         (has keys: intelligence.round_one, intelligence.global,
          decision, trade_plan, market)
    """

    intelligence = raw.get("intelligence", {}) or {}
    round_one = intelligence.get("round_one", {}) or {}
    market = raw.get("market", {}) or {}

    reference_tf = _pick_reference_timeframe(round_one)
    modules = round_one.get(reference_tf, {}) if reference_tf else {}

    findings = {}
    bullish_evidence = []
    bearish_evidence = []

    for module_name, insight in modules.items():
        finding = _finding_from_insight(module_name, insight)
        findings[module_name] = finding

        if finding.direction == "bullish" and finding.summary:
            bullish_evidence.append(finding.summary)
        elif finding.direction == "bearish" and finding.summary:
            bearish_evidence.append(finding.summary)

    context = TradingAnalysisContext(
        symbol=symbol,
        market=market,
        timeframes=round_one,
        findings=findings,
        bullish_evidence=bullish_evidence,
        bearish_evidence=bearish_evidence,
    )

    return context
