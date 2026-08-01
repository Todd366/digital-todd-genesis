from __future__ import annotations

from typing import Any, Dict, Optional

import pandas as pd

from core.trading.analysis_types import (
    ModuleFinding,
    TradingAnalysisContext,
)

from engines.bstm_x.core.analysis_modules import (
    module_psych,
    module_structure,
    module_order_flow,
    module_liquidity,
    module_fvg,
    module_true_open,
    module_quarterly,
)


class BSTMModuleAdapter:
    """
    Adapter between the existing BSTM-X eight-module
    analytical framework and the Digital Todd cognitive
    intelligence architecture.

    The existing BSTM-X modules remain the analytical
    faculties.

    This adapter does not replace them.

    It normalizes their outputs into ModuleFinding
    objects so Digital Todd can interpret, compare,
    debate, and synthesize their evidence.
    """

    name = "BSTM-X Eight Module Adapter"

    MODULES = (
        "psychological_levels",
        "market_structure",
        "order_flow",
        "trend_line_liquidity",
        "fair_value_gaps",
        "true_open_close",
        "quarterly_theory",
        "risk_trade_management",
    )

    def __init__(
        self,
        risk_manager: Optional[Any] = None,
    ):

        self.risk_manager = risk_manager

    # --------------------------------------------------
    # NORMALIZATION
    # --------------------------------------------------

    def _normalize_result(
        self,
        module_name: str,
        result: Any,
    ) -> ModuleFinding:
        """
        Convert an existing BSTM-X module result into
        the structured Digital Todd ModuleFinding format.

        Supports the legacy BSTM-X insight object/dictionary
        style without changing the original module code.
        """

        if isinstance(result, ModuleFinding):

            result.module = module_name

            return result

        if isinstance(result, dict):

            bias = result.get(
                "bias",
                result.get(
                    "direction",
                    0,
                ),
            )

            if bias == 1:
                direction = "bullish"

            elif bias == -1:
                direction = "bearish"

            else:
                direction = "neutral"

            confidence = result.get(
                "confidence",
                0,
            )

            try:
                confidence = float(
                    confidence
                )

                if confidence > 1:
                    confidence /= 100.0

            except (
                TypeError,
                ValueError,
            ):

                confidence = 0.0

            evidence = result.get(
                "evidence",
                [],
            )

            if isinstance(
                evidence,
                str,
            ):

                evidence = [
                    evidence
                ]

            risks = result.get(
                "risks",
                result.get(
                    "against",
                    [],
                ),
            )

            if isinstance(
                risks,
                str,
            ):

                risks = [
                    risks
                ]

            summary = result.get(
                "summary",
                result.get(
                    "conclusion",
                    "",
                ),
            )

            return ModuleFinding(

                module=module_name,

                status=(
                    "analyzed"
                    if result
                    else "unknown"
                ),

                direction=direction,

                confidence=confidence,

                summary=str(
                    summary
                ),

                evidence=list(
                    evidence
                ),

                risks=list(
                    risks
                ),

                data=dict(
                    result
                ),

            )

        # --------------------------------------------------
        # LEGACY BSTM-X INSIGHT OBJECT
        # --------------------------------------------------

        bias = getattr(
            result,
            "bias",
            0,
        )

        if bias == 1:
            direction = "bullish"

        elif bias == -1:
            direction = "bearish"

        else:
            direction = "neutral"

        confidence = getattr(
            result,
            "confidence",
            0,
        )

        try:

            confidence = float(
                confidence
            )

            if confidence > 1:

                confidence /= 100.0

        except (
            TypeError,
            ValueError,
        ):

            confidence = 0.0

        evidence = getattr(
            result,
            "evidence",
            [],
        )

        risks = getattr(
            result,
            "against",
            getattr(
                result,
                "risks",
                [],
            ),
        )

        summary = getattr(
            result,
            "conclusion",
            getattr(
                result,
                "summary",
                "",
            ),
        )

        observation = getattr(
            result,
            "observation",
            "",
        )

        event = getattr(
            result,
            "event",
            "",
        )

        if observation:

            evidence = list(
                evidence
            )

            evidence.append(
                str(
                    observation
                )
            )

        if event:

            evidence = list(
                evidence
            )

            evidence.append(
                str(
                    event
                )
            )

        if isinstance(
            evidence,
            str,
        ):

            evidence = [
                evidence
            ]

        if isinstance(
            risks,
            str,
        ):

            risks = [
                risks
            ]

        return ModuleFinding(

            module=module_name,

            status="analyzed",

            direction=direction,

            confidence=confidence,

            summary=str(
                summary
            ),

            evidence=list(
                evidence
            ),

            risks=list(
                risks
            ),

            data={

                "legacy_result":
                    result,

            },

        )

    # --------------------------------------------------
    # MODULE EXECUTION
    # --------------------------------------------------

    def analyze(
        self,
        df: pd.DataFrame,
    ) -> TradingAnalysisContext:
        """
        Run the existing BSTM-X analytical faculties
        and place their findings into a shared
        Digital Todd TradingAnalysisContext.

        Digital Todd is not making the final decision here.
        """

        context = (
            TradingAnalysisContext(
                symbol="XAUUSD"
            )
        )

        context.metadata[
            "source"
        ] = (
            "existing_bstm_x_eight_module_framework"
        )

        context.metadata[
            "intelligence_owner"
        ] = (
            "Digital Todd"
        )

        # --------------------------------------------------
        # MODULE 01 — PSYCHOLOGICAL LEVELS
        # --------------------------------------------------

        try:

            result = module_psych(
                df
            )

            context.add_finding(

                self._normalize_result(

                    "psychological_levels",

                    result,

                )

            )

        except Exception as exc:

            context.add_finding(

                ModuleFinding(

                    module=(
                        "psychological_levels"
                    ),

                    status="error",

                    summary=(
                        "Psychological levels "
                        "module failed."
                    ),

                    risks=[
                        str(
                            exc
                        )
                    ],

                )

            )

        # --------------------------------------------------
        # MODULE 02 — MARKET STRUCTURE
        # --------------------------------------------------

        try:

            result = module_structure(
                df
            )

            context.add_finding(

                self._normalize_result(

                    "market_structure",

                    result,

                )

            )

        except Exception as exc:

            context.add_finding(

                ModuleFinding(

                    module=(
                        "market_structure"
                    ),

                    status="error",

                    summary=(
                        "Market structure "
                        "module failed."
                    ),

                    risks=[
                        str(
                            exc
                        )
                    ],

                )

            )

        # --------------------------------------------------
        # MODULE 03 — ORDER FLOW
        # --------------------------------------------------

        try:

            result = module_order_flow(
                df
            )

            context.add_finding(

                self._normalize_result(

                    "order_flow",

                    result,

                )

            )

        except Exception as exc:

            context.add_finding(

                ModuleFinding(

                    module="order_flow",

                    status="error",

                    summary=(
                        "Order flow "
                        "module failed."
                    ),

                    risks=[
                        str(
                            exc
                        )
                    ],

                )

            )

        # --------------------------------------------------
        # MODULE 04 — TREND-LINE LIQUIDITY
        # --------------------------------------------------

        try:

            result = module_liquidity(
                df
            )

            context.add_finding(

                self._normalize_result(

                    "trend_line_liquidity",

                    result,

                )

            )

        except Exception as exc:

            context.add_finding(

                ModuleFinding(

                    module=(
                        "trend_line_liquidity"
                    ),

                    status="error",

                    summary=(
                        "Trend-line liquidity "
                        "module failed."
                    ),

                    risks=[
                        str(
                            exc
                        )
                    ],

                )

            )

        # --------------------------------------------------
        # MODULE 05 — FAIR VALUE GAPS
        # --------------------------------------------------

        try:

            result = module_fvg(
                df
            )

            context.add_finding(

                self._normalize_result(

                    "fair_value_gaps",

                    result,

                )

            )

        except Exception as exc:

            context.add_finding(

                ModuleFinding(

                    module=(
                        "fair_value_gaps"
                    ),

                    status="error",

                    summary=(
                        "Fair Value Gap "
                        "module failed."
                    ),

                    risks=[
                        str(
                            exc
                        )
                    ],

                )

            )

        # --------------------------------------------------
        # MODULE 06 — TRUE OPEN / TRUE CLOSE
        # --------------------------------------------------

        try:

            result = module_true_open(
                df
            )

            context.add_finding(

                self._normalize_result(

                    "true_open_close",

                    result,

                )

            )

        except Exception as exc:

            context.add_finding(

                ModuleFinding(

                    module=(
                        "true_open_close"
                    ),

                    status="error",

                    summary=(
                        "True Open / True Close "
                        "module failed."
                    ),

                    risks=[
                        str(
                            exc
                        )
                    ],

                )

            )

        # --------------------------------------------------
        # MODULE 07 — QUARTERLY THEORY
        # --------------------------------------------------

        try:

            result = module_quarterly(
                df
            )

            context.add_finding(

                self._normalize_result(

                    "quarterly_theory",

                    result,

                )

            )

        except Exception as exc:

            context.add_finding(

                ModuleFinding(

                    module=(
                        "quarterly_theory"
                    ),

                    status="error",

                    summary=(
                        "Quarterly Theory "
                        "module failed."
                    ),

                    risks=[
                        str(
                            exc
                        )
                    ],

                )

            )

        # --------------------------------------------------
        # MODULE 08 — RISK & TRADE MANAGEMENT
        #
        # This module is intentionally reserved for
        # Digital Todd's risk-management layer.
        #
        # Existing BSTM-X risk logic will be connected
        # here rather than duplicated.
        # --------------------------------------------------

        context.add_finding(

            ModuleFinding(

                module=(
                    "risk_trade_management"
                ),

                status=(
                    "awaiting_context"
                ),

                direction=(
                    "neutral"
                ),

                confidence=0.0,

                summary=(

                    "Risk and trade management "
                    "requires a proposed setup, "
                    "entry, stop loss, targets, "
                    "and account-risk context."

                ),

                evidence=[],

                risks=[

                    (
                        "No final trade decision "
                        "has been made by Digital Todd."
                    )

                ],

                data={

                    "risk_engine":
                        "pending_integration",

                },

            )

        )

        context.metadata[
            "module_count"
        ] = len(
            context.findings
        )

        context.metadata[
            "modules_complete"
        ] = (

            len(
                context.findings
            )
            == 8

        )

        return context
