from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ModuleFinding:
    """
    A structured observation produced by one specialized
    trading-analysis module.

    Modules provide evidence.
    Digital Todd remains responsible for interpretation
    and final decision-making.
    """

    module: str

    status: str = "unknown"

    direction: str = "neutral"

    confidence: float = 0.0

    summary: str = ""

    evidence: List[str] = field(
        default_factory=list
    )

    risks: List[str] = field(
        default_factory=list
    )

    data: Dict[str, Any] = field(
        default_factory=dict
    )

    def to_dict(
        self
    ) -> Dict[str, Any]:

        return {
            "module": self.module,
            "status": self.status,
            "direction": self.direction,
            "confidence": self.confidence,
            "summary": self.summary,
            "evidence": list(
                self.evidence
            ),
            "risks": list(
                self.risks
            ),
            "data": dict(
                self.data
            ),
        }


@dataclass
class TradingAnalysisContext:
    """
    Shared analytical context passed through the BSTM-X
    trading intelligence pipeline.

    The context contains observations from specialized
    modules. It does not contain a final trading decision
    until Digital Todd synthesizes the evidence.
    """

    symbol: str = "XAUUSD"

    market: Dict[str, Any] = field(
        default_factory=dict
    )

    timeframes: Dict[str, Any] = field(
        default_factory=dict
    )

    findings: Dict[str, ModuleFinding] = field(
        default_factory=dict
    )

    bullish_evidence: List[str] = field(
        default_factory=list
    )

    bearish_evidence: List[str] = field(
        default_factory=list
    )

    risks: List[str] = field(
        default_factory=list
    )

    metadata: Dict[str, Any] = field(
        default_factory=dict
    )

    def add_finding(
        self,
        finding: ModuleFinding
    ) -> None:

        self.findings[
            finding.module
        ] = finding

        self.bullish_evidence.extend(
            [
                evidence
                for evidence in finding.evidence
                if finding.direction == "bullish"
            ]
        )

        self.bearish_evidence.extend(
            [
                evidence
                for evidence in finding.evidence
                if finding.direction == "bearish"
            ]
        )

        self.risks.extend(
            finding.risks
        )

    def get_finding(
        self,
        module: str
    ) -> Optional[ModuleFinding]:

        return self.findings.get(
            module
        )

    def to_dict(
        self
    ) -> Dict[str, Any]:

        return {
            "symbol": self.symbol,
            "market": dict(
                self.market
            ),
            "timeframes": dict(
                self.timeframes
            ),
            "findings": {
                name: finding.to_dict()
                for name, finding
                in self.findings.items()
            },
            "bullish_evidence": list(
                self.bullish_evidence
            ),
            "bearish_evidence": list(
                self.bearish_evidence
            ),
            "risks": list(
                self.risks
            ),
            "metadata": dict(
                self.metadata
            ),
        }
