from __future__ import annotations

import numpy as np
import pandas as pd

from engines.bstm_x.core.data_engine import MarketDataEngine


VALID_THRESHOLD = 40

TF_WEIGHTS = {
    "D1": 5,
    "H4": 3,
    "H1": 2,
    "M15": 1,
    "M1": 0.5,
}

CONF_WEIGHTS = {
    "agreement": 0.40,
    "avg_conf": 0.35,
    "density": 0.25,
}

FRESHNESS_MULTIPLIER = {
    0: 1.00,
    1: 0.95,
    2: 0.90,
}


# ----------------------------------------------------------------------
# ANALYSIS MODULES
# ----------------------------------------------------------------------

from engines.bstm_x.core.analysis_modules import (
    MODULES,
)


# ----------------------------------------------------------------------
# ROUND ONE
# ----------------------------------------------------------------------

def run_round_one(
    timeframes,
):
    return {
        timeframe: {
            module_name: module(
                df
            )
            for module_name, module
            in MODULES.items()
        }
        for timeframe, df
        in timeframes.items()
    }


# ----------------------------------------------------------------------
# NARRATIVE
# ----------------------------------------------------------------------

def build_narrative(
    tf_name,
    modules,
    threshold=VALID_THRESHOLD,
):
    total_modules = len(
        modules
    )

    validated = {
        name: module
        for name, module
        in modules.items()
        if module[
            "confidence"
        ] >= threshold
    }

    if not validated:
        return {
            "story":
                "No module has reached the validation threshold yet.",
            "net_bias": 0.0,
            "confidence": 0.0,
            "avg_confidence": 0.0,
            "evidence_density": 0.0,
            "label": "neutral/mixed",
            "validated_count": 0,
            "total_modules": total_modules,
        }

    weighted_bias = sum(
        module["bias"]
        * module["confidence"]
        for module
        in validated.values()
    )

    weight_total = sum(
        module["confidence"]
        for module
        in validated.values()
    )

    net_bias = (
        weighted_bias
        / weight_total
    )

    avg_confidence = round(
        weight_total
        / len(
            validated
        ),
        1,
    )

    evidence_density = round(
        len(
            validated
        )
        / total_modules,
        3,
    )

    lines = [
        f"{name}: {module['conclusion']}"
        for name, module
        in validated.items()
    ]

    story = " | ".join(
        lines
    )

    label = (
        "bullish"
        if net_bias > 0.15
        else "bearish"
        if net_bias < -0.15
        else "neutral/mixed"
    )

    return {
        "story": story,
        "net_bias": round(
            net_bias,
            2,
        ),
        "confidence": avg_confidence,
        "avg_confidence": avg_confidence,
        "evidence_density": evidence_density,
        "label": label,
        "validated_count": len(
            validated
        ),
        "total_modules": total_modules,
    }


# ----------------------------------------------------------------------
# GLOBAL CONFIDENCE
# ----------------------------------------------------------------------

def compute_global(
    narratives,
    weights=TF_WEIGHTS,
    stale=None,
):
    weighted_bias_sum = 0.0
    weight_total = 0.0
    weight_norm = 0.0

    for timeframe, narrative in narratives.items():

        weight = weights.get(
            timeframe,
            1,
        )

        weighted_bias_sum += (
            narrative["net_bias"]
            * narrative["confidence"]
            * weight
        )

        weight_total += (
            narrative["confidence"]
            * weight
        )

        weight_norm += weight

    combined_bias = (
        weighted_bias_sum
        / weight_total
        if weight_total
        else 0.0
    )

    side = (
        1
        if combined_bias > 0.05
        else -1
        if combined_bias < -0.05
        else 0
    )

    agreement_weighted = 0.0
    avgconf_weighted = 0.0
    density_weighted = 0.0

    for timeframe, narrative in narratives.items():

        weight = weights.get(
            timeframe,
            1,
        )

        narrative_side = (
            1
            if narrative["label"] == "bullish"
            else -1
            if narrative["label"] == "bearish"
            else 0
        )

        if (
            side != 0
            and narrative_side == side
        ) or (
            side == 0
            and narrative_side == 0
        ):
            agreement_weighted += weight

        avgconf_weighted += (
            narrative.get(
                "avg_confidence",
                narrative["confidence"],
            )
            * weight
        )

        density_weighted += (
            narrative.get(
                "evidence_density",
                0.0,
            )
            * weight
        )

    agreement_score = (
        agreement_weighted
        / weight_norm
        if weight_norm
        else 0.0
    )

    avg_module_conf = (
        avgconf_weighted
        / weight_norm
        if weight_norm
        else 0.0
    )

    evidence_density = (
        density_weighted
        / weight_norm
        if weight_norm
        else 0.0
    )

    base_confidence = (
        CONF_WEIGHTS["agreement"]
        * agreement_score
        * 100
        + CONF_WEIGHTS["avg_conf"]
        * avg_module_conf
        + CONF_WEIGHTS["density"]
        * evidence_density
        * 100
    )

    stale = stale or {}

    stale_count = sum(
        1
        for value
        in stale.values()
        if value
    )

    freshness_multiplier = (
        FRESHNESS_MULTIPLIER.get(
            stale_count,
            0.80,
        )
    )

    confidence = round(
        base_confidence
        * freshness_multiplier,
        1,
    )

    verdict = (
        "Bullish evidence stronger"
        if side == 1
        else
        "Bearish evidence stronger"
        if side == -1
        else
        "Evidence mixed — no clear edge"
    )

    return {
        "side": side,
        "confidence": confidence,
        "verdict": verdict,
        "combined_bias": round(
            combined_bias,
            3,
        ),
        "agreement_score": round(
            agreement_score,
            2,
        ),
        "avg_module_conf": round(
            avg_module_conf,
            1,
        ),
        "evidence_density": round(
            evidence_density,
            2,
        ),
        "freshness_multiplier":
            freshness_multiplier,
    }


# ----------------------------------------------------------------------
# M1 CONFIRMATION
# ----------------------------------------------------------------------

def m1_confirmation(
    round_one,
):
    m1 = round_one.get(
        "M1",
        {},
    )

    liquidity = m1.get(
        "liquidity",
        {},
    )

    structure = m1.get(
        "structure",
        {},
    )

    swept = (
        liquidity.get(
            "bias",
            0,
        )
        != 0
    )

    event = structure.get(
        "evidence",
        "",
    )

    has_bos = (
        "BOS" in event
        or "CHOCH" in event
    )

    return (
        bool(
            swept
            and has_bos
        ),
        swept,
        event,
    )


# ----------------------------------------------------------------------
# COMPLETE ANALYSIS
# ----------------------------------------------------------------------

class BSTMEngine:

    def __init__(
        self,
        data_engine=None,
    ):
        self.data_engine = (
            data_engine
            or MarketDataEngine()
        )

    def analyze(
        self,
    ):
        timeframes, stale = (
            self.data_engine.get_timeframes()
        )

        round_one = run_round_one(
            timeframes,
        )

        narratives = {
            timeframe: build_narrative(
                timeframe,
                modules,
            )
            for timeframe, modules
            in round_one.items()
        }

        global_result = compute_global(
            narratives,
            stale=stale,
        )

        confirmed, swept, event = (
            m1_confirmation(
                round_one,
            )
        )

        return {
            "timeframes": timeframes,
            "stale": stale,
            "round_one": round_one,
            "narratives": narratives,
            "global": global_result,
            "m1_confirmation": {
                "confirmed": confirmed,
                "swept": swept,
                "event": event,
            },
        }
