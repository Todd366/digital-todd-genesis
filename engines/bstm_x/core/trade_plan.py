from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, Optional


@dataclass
class TradePlan:
    """
    Non-executing trade plan for Digital Todd.

    This object describes what Digital Todd believes should happen.
    It does NOT place orders.
    """

    action: str
    side: Optional[str]

    entry: Optional[float]
    stop_loss: Optional[float]
    take_profit_1: Optional[float]
    take_profit_2: Optional[float]
    take_profit_3: Optional[float]

    stop_distance: Optional[float]
    target_distance: Optional[float]

    tick_size: float
    stop_ticks: Optional[float]
    target_ticks: Optional[float]

    risk_reward_tp1: Optional[float]
    risk_reward_tp2: Optional[float]
    risk_reward_tp3: Optional[float]

    confidence: float
    approved: bool

    reason: str
    invalidation: str

    market_context: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class TradePlanEngine:
    """
    Converts a Digital Todd trading decision into a structured
    non-executing trade plan.

    Current purpose:
        - Generate LONG / SHORT plans
        - Generate WAIT plans
        - Calculate price distances
        - Calculate tick distances
        - Calculate risk/reward
        - Provide invalidation logic

    This engine does NOT execute trades.
    """

    def __init__(
        self,
        tick_size: float = 0.10,
        minimum_risk_reward: float = 2.0,
    ):
        self.tick_size = tick_size
        self.minimum_risk_reward = minimum_risk_reward

    def build(
        self,
        decision: Any,
        current_price: float,
        entry: Optional[float] = None,
        stop_loss: Optional[float] = None,
        take_profit_1: Optional[float] = None,
        take_profit_2: Optional[float] = None,
        take_profit_3: Optional[float] = None,
    ) -> TradePlan:

        decision_data = (
            decision.to_dict()
            if hasattr(decision, "to_dict")
            else decision
        )

        action = decision_data.get("action", "WAIT")
        side = decision_data.get("side")
        confidence = float(
            decision_data.get("confidence", 0.0)
        )

        context = {
            "global_bias": decision_data.get("global_bias"),
            "global_confidence": decision_data.get(
                "global_confidence"
            ),
            "agreement_score": decision_data.get(
                "agreement_score"
            ),
            "evidence_density": decision_data.get(
                "evidence_density"
            ),
            "m1_confirmed": decision_data.get(
                "m1_confirmed"
            ),
            "m1_event": decision_data.get(
                "m1_event"
            ),
            "timeframe_alignment": decision_data.get(
                "timeframe_alignment"
            ),
            "current_price": current_price,
        }

        # ---------------------------------------------------------
        # WAIT
        # ---------------------------------------------------------

        if action == "WAIT":
            return TradePlan(
                action="WAIT",
                side=None,
                entry=None,
                stop_loss=None,
                take_profit_1=None,
                take_profit_2=None,
                take_profit_3=None,
                stop_distance=None,
                target_distance=None,
                tick_size=self.tick_size,
                stop_ticks=None,
                target_ticks=None,
                risk_reward_tp1=None,
                risk_reward_tp2=None,
                risk_reward_tp3=None,
                confidence=confidence,
                approved=False,
                reason=decision_data.get(
                    "reason",
                    "Trading conditions are not currently valid.",
                ),
                invalidation=(
                    "No active trade idea. Wait for the decision "
                    "engine to produce a confirmed LONG or SHORT."
                ),
                market_context=context,
            )

        # ---------------------------------------------------------
        # Validate required values
        # ---------------------------------------------------------

        if entry is None:
            entry = current_price

        if stop_loss is None:
            return self._rejected(
                action,
                side,
                confidence,
                "No stop-loss level supplied.",
                "A valid stop-loss is required before a trade plan "
                "can be approved.",
                context,
            )

        if take_profit_1 is None:
            return self._rejected(
                action,
                side,
                confidence,
                "No primary take-profit level supplied.",
                "A valid take-profit is required before a trade plan "
                "can be approved.",
                context,
            )

        # ---------------------------------------------------------
        # Directional validation
        # ---------------------------------------------------------

        if side == "LONG":

            if stop_loss >= entry:
                return self._rejected(
                    action,
                    side,
                    confidence,
                    "Invalid LONG stop-loss.",
                    "For LONG trades, stop-loss must be below entry.",
                    context,
                )

            if take_profit_1 <= entry:
                return self._rejected(
                    action,
                    side,
                    confidence,
                    "Invalid LONG take-profit.",
                    "For LONG trades, take-profit must be above entry.",
                    context,
                )

            stop_distance = entry - stop_loss
            target_distance = take_profit_1 - entry

        elif side == "SHORT":

            if stop_loss <= entry:
                return self._rejected(
                    action,
                    side,
                    confidence,
                    "Invalid SHORT stop-loss.",
                    "For SHORT trades, stop-loss must be above entry.",
                    context,
                )

            if take_profit_1 >= entry:
                return self._rejected(
                    action,
                    side,
                    confidence,
                    "Invalid SHORT take-profit.",
                    "For SHORT trades, take-profit must be below entry.",
                    context,
                )

            stop_distance = stop_loss - entry
            target_distance = entry - take_profit_1

        else:
            return self._rejected(
                action,
                side,
                confidence,
                "Unknown trade direction.",
                "Only LONG and SHORT plans can be constructed.",
                context,
            )

        # ---------------------------------------------------------
        # Tick calculations
        # ---------------------------------------------------------

        stop_ticks = stop_distance / self.tick_size
        target_ticks = target_distance / self.tick_size

        # ---------------------------------------------------------
        # Risk / reward
        # ---------------------------------------------------------

        rr_tp1 = target_distance / stop_distance

        rr_tp2 = None
        rr_tp3 = None

        if take_profit_2 is not None:
            if side == "LONG":
                distance = take_profit_2 - entry
            else:
                distance = entry - take_profit_2

            if distance > 0:
                rr_tp2 = distance / stop_distance

        if take_profit_3 is not None:
            if side == "LONG":
                distance = take_profit_3 - entry
            else:
                distance = entry - take_profit_3

            if distance > 0:
                rr_tp3 = distance / stop_distance

        # ---------------------------------------------------------
        # Minimum R:R gate
        # ---------------------------------------------------------

        if rr_tp1 < self.minimum_risk_reward:
            return self._rejected(
                action,
                side,
                confidence,
                (
                    f"Primary target provides only "
                    f"{rr_tp1:.2f}R, below the required "
                    f"{self.minimum_risk_reward:.2f}R."
                ),
                (
                    "Trade is invalid unless the target is improved "
                    "or the stop/entry structure changes."
                ),
                context,
            )

        return TradePlan(
            action=action,
            side=side,
            entry=entry,
            stop_loss=stop_loss,
            take_profit_1=take_profit_1,
            take_profit_2=take_profit_2,
            take_profit_3=take_profit_3,
            stop_distance=stop_distance,
            target_distance=target_distance,
            tick_size=self.tick_size,
            stop_ticks=stop_ticks,
            target_ticks=target_ticks,
            risk_reward_tp1=rr_tp1,
            risk_reward_tp2=rr_tp2,
            risk_reward_tp3=rr_tp3,
            confidence=confidence,
            approved=True,
            reason=(
                "Trade decision passed the trade-plan validation "
                "and minimum risk/reward requirement."
            ),
            invalidation=(
                "The trade idea is invalidated if price reaches "
                "the stop-loss level or the underlying market thesis "
                "is structurally invalidated."
            ),
            market_context=context,
        )

    def _rejected(
        self,
        action: str,
        side: Optional[str],
        confidence: float,
        reason: str,
        invalidation: str,
        context: Dict[str, Any],
    ) -> TradePlan:

        return TradePlan(
            action=action,
            side=side,
            entry=None,
            stop_loss=None,
            take_profit_1=None,
            take_profit_2=None,
            take_profit_3=None,
            stop_distance=None,
            target_distance=None,
            tick_size=self.tick_size,
            stop_ticks=None,
            target_ticks=None,
            risk_reward_tp1=None,
            risk_reward_tp2=None,
            risk_reward_tp3=None,
            confidence=confidence,
            approved=False,
            reason=reason,
            invalidation=invalidation,
            market_context=context,
        )
