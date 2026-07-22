"""
Rule-based BUY / SELL / HOLD decision layer on top of the ML ensemble output.
Also produces the human-readable explanation (reasons, positive/negative
factors, risk level) required by the product spec — this is the
explainable-AI layer, not a black-box label.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from app.ml.ensemble import EnsemblePrediction


@dataclass
class Decision:
    action: str
    confidence: float
    reasons: list[str] = field(default_factory=list)
    positive_factors: list[str] = field(default_factory=list)
    negative_factors: list[str] = field(default_factory=list)
    risk_level: str = "Medium"
    risk_factors: list[str] = field(default_factory=list)
    ai_explanation: str = ""


def evaluate(pred: EnsemblePrediction, row: pd.Series, sentiment_score: float, technical_signal: str) -> Decision:
    positive, negative, reasons, risks = [], [], [], []

    if pd.notna(row.get("ema_9_dist")) and row["ema_9_dist"] > 0 and pd.notna(row.get("ema_21_dist")) and row["ema_21_dist"] > 0:
        positive.append("Price trading above both 9-EMA and 21-EMA")
        reasons.append("Price above short/medium-term moving averages")
    else:
        negative.append("Price below short/medium-term moving averages")

    if pd.notna(row.get("sma_50_dist")) and row["sma_50_dist"] > 0:
        positive.append("Price above 50-day moving average")
        reasons.append("Price above 50-day moving average")
    elif pd.notna(row.get("sma_50_dist")):
        negative.append("Price below 50-day moving average")

    if pd.notna(row.get("macd")) and pd.notna(row.get("macd_hist")):
        if row["macd_hist"] > 0:
            positive.append("Bullish MACD crossover")
            reasons.append("Bullish MACD crossover")
        else:
            negative.append("Bearish MACD crossover")

    rsi = row.get("rsi_14")
    if pd.notna(rsi):
        if rsi > 70:
            risks.append(f"RSI at {rsi:.0f} — approaching overbought territory, pullback risk")
        elif rsi < 30:
            risks.append(f"RSI at {rsi:.0f} — oversold, bounce possible but downtrend may persist")
        elif rsi > 50:
            positive.append(f"RSI at {rsi:.0f} shows healthy bullish momentum")

    rel_vol = row.get("relative_volume")
    if pd.notna(rel_vol):
        if rel_vol >= 2:
            positive.append(f"Volume {rel_vol:.1f}x the 20-day average, indicating strong participation")
            reasons.append(f"High relative volume ({rel_vol:.1f}x average)")
        elif rel_vol < 0.5:
            risks.append("Below-average volume — low conviction behind the move")

    if sentiment_score > 0.2:
        positive.append("Positive news/market sentiment")
        reasons.append("Positive market sentiment")
    elif sentiment_score < -0.2:
        negative.append("Negative news/market sentiment")
        reasons.append("Negative market sentiment")

    if technical_signal == "Bullish":
        reasons.append("Technical structure is bullish across indicators")
    elif technical_signal == "Bearish":
        reasons.append("Technical structure is bearish across indicators")

    adx = row.get("adx_14")
    if pd.notna(adx) and adx > 25:
        reasons.append(f"Strong trend strength (ADX {adx:.0f})")
    elif pd.notna(adx) and adx < 15:
        risks.append(f"Weak trend strength (ADX {adx:.0f}) — sideways/choppy risk")

    # --- Action decision ---
    # A 3-class next-day-direction classifier has a 33% random baseline, and
    # real markets are close enough to a random walk that even a genuinely
    # useful model typically peaks in the 40-55% confidence range — it will
    # essentially never hit a naive "70% confidence" bar. Calibrating the
    # action threshold to what this ensemble actually outputs (rather than
    # an arbitrary round number) is what makes BUY/SELL ever fire; the
    # confidence value shown to the user is always the real, uninflated
    # model output, never adjusted to look more decisive than it is.
    confidence = pred.confidence
    strong_conviction = len(positive) >= len(negative) + 2 or len(negative) >= len(positive) + 2

    if pred.direction == "SIDEWAYS" or confidence < 38:
        action = "HOLD"
    elif pred.direction == "UP" and len(positive) >= len(negative):
        action = "BUY" if (confidence >= 42 or strong_conviction) else "HOLD"
    elif pred.direction == "DOWN" and len(negative) >= len(positive):
        action = "SELL" if (confidence >= 42 or strong_conviction) else "HOLD"
    else:
        action = "HOLD"

    # --- Risk level ---
    volatility = row.get("volatility_10d")
    risk_score = len(risks)
    if pd.notna(volatility) and volatility > 0.03:
        risk_score += 1
        risks.append(f"Elevated 10-day volatility ({volatility * 100:.1f}%)")
    if risk_score >= 2:
        risk_level = "High"
    elif risk_score == 1:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    explanation = _build_explanation(action, positive, negative, risks, confidence)

    return Decision(
        action=action,
        confidence=confidence,
        reasons=reasons or ["Model-driven signal with no single dominant technical factor"],
        positive_factors=positive,
        negative_factors=negative,
        risk_level=risk_level,
        risk_factors=risks or ["No elevated risk factors identified"],
        ai_explanation=explanation,
    )


def _build_explanation(action: str, positive: list[str], negative: list[str], risks: list[str], confidence: float) -> str:
    lead = {
        "BUY": f"{action} signal generated ({confidence:.0f}% model confidence) because ",
        "SELL": f"{action} signal generated ({confidence:.0f}% model confidence) because ",
        "HOLD": f"{action} recommended ({confidence:.0f}% model confidence) because ",
    }[action]
    drivers = positive if action == "BUY" else (negative if action == "SELL" else (positive + negative)[:2])
    driver_text = "; ".join(drivers[:3]).lower() if drivers else "signals are mixed with no dominant trend"
    risk_text = f" However, {risks[0].lower()}." if risks else ""
    return f"{lead}{driver_text}.{risk_text}"
