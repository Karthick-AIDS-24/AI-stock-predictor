"""
News + sentiment analysis. Pulls real headlines via the market data provider
(Yahoo Finance ticker news) and scores them with VADER (rule-based NLP
sentiment, no mock scores) tuned slightly for financial headline phrasing.
"""
from __future__ import annotations

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()

_FINANCE_LEXICON_BOOST = {
    "beats estimates": 2.5, "misses estimates": -2.5, "upgraded": 2.0, "downgraded": -2.0,
    "record profit": 2.5, "record loss": -2.5, "scam": -3.0, "fraud": -3.0,
    "buyback": 1.5, "expansion": 1.0, "layoffs": -2.0, "strike": -1.5,
    "rbi rate cut": 2.0, "rbi rate hike": -1.0, "regulatory probe": -2.0,
}
_analyzer.lexicon.update(_FINANCE_LEXICON_BOOST)


def score_headline(text: str) -> dict:
    scores = _analyzer.polarity_scores(text or "")
    compound = scores["compound"]
    label = "Positive" if compound > 0.15 else "Negative" if compound < -0.15 else "Neutral"
    return {
        "sentiment_score": round(compound, 3),
        "sentiment_label": label,
        "positive": scores["pos"],
        "negative": scores["neg"],
        "neutral": scores["neu"],
    }


def aggregate_sentiment(headlines: list[dict]) -> dict:
    if not headlines:
        return {"sentiment_score": 0.0, "sentiment_label": "Neutral", "summary": "No recent news available; sentiment neutral by default."}

    scored = [score_headline(h.get("title", "")) for h in headlines]
    avg_score = sum(s["sentiment_score"] for s in scored) / len(scored)
    label = "Positive" if avg_score > 0.15 else "Negative" if avg_score < -0.15 else "Neutral"

    pos_count = sum(1 for s in scored if s["sentiment_label"] == "Positive")
    neg_count = sum(1 for s in scored if s["sentiment_label"] == "Negative")

    if label == "Positive":
        summary = f"Market sentiment is moderately positive, driven by {pos_count} positive vs {neg_count} negative headlines recently."
    elif label == "Negative":
        summary = f"Market sentiment is cautious/negative, with {neg_count} negative vs {pos_count} positive headlines recently."
    else:
        summary = "Market sentiment is broadly neutral with mixed news flow."

    return {"sentiment_score": round(avg_score, 3), "sentiment_label": label, "summary": summary, "per_headline": scored}
