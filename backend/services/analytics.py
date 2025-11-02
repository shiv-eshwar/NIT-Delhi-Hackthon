from __future__ import annotations

from typing import Dict, List, Tuple

from ..utils import get_logger

logger = get_logger("AnalyticsService")


def classify_recommendation(current: float, buy: float, change_pct: float) -> str:
    """Heuristic classification used for BUY/HOLD/SELL.

    - SELL if short-term change is strongly negative or drawdown exceeds 5%.
    - BUY if price is below cost basis and near-term change is positive.
    - HOLD otherwise.
    """
    if buy <= 0:
        # No cost basis available, default to HOLD based on momentum
        if change_pct <= -3:
            return "SELL"
        if change_pct >= 3:
            return "BUY"
        return "HOLD"

    drawdown = ((current - buy) / buy) * 100.0
    if change_pct <= -3.0 or drawdown <= -5.0:
        return "SELL"
    if current < buy and change_pct >= 0.5:
        return "BUY"
    return "HOLD"


def sentiment_score(change_pct: float) -> Tuple[int, str]:
    """Map percent change to a 0-100 score and label.

    Score centers at 50; +/- 8.33 per 1% change, clipped to [0, 100].
    """
    score = int(max(0, min(100, 50 + change_pct * 8.33)))
    label = "Positive" if score >= 60 else "Negative" if score <= 40 else "Neutral"
    return score, label


def technical_bullets(prices: List[float]) -> List[str]:
    if not prices:
        return ["Insufficient price history for technical signals."]
    # Latest last
    latest = prices[-1]
    sma5 = sum(prices[-5:]) / min(len(prices), 5)
    sma10 = sum(prices[-10:]) / min(len(prices), 10)
    bullets = []
    bullets.append(f"Price {'above' if latest >= sma5 else 'below'} SMA-5 (≈ {sma5:.2f}).")
    bullets.append(f"Price {'above' if latest >= sma10 else 'below'} SMA-10 (≈ {sma10:.2f}).")
    # Simple momentum
    if len(prices) >= 3:
        momentum = latest - prices[-3]
        bullets.append(f"3-tick momentum {'up' if momentum >= 0 else 'down'} (Δ {momentum:.2f}).")
    return bullets


def fundamental_bullets(current: float, buy: float, shares: int) -> List[str]:
    mv = current * shares
    cb = buy * shares
    pnl = mv - cb
    pnl_pct = ((current - buy) / buy) * 100.0 if buy > 0 else 0.0
    bullets = [
        f"Unrealized P&L: {'+' if pnl >= 0 else ''}{pnl:.2f} ({pnl_pct:.2f}%).",
        f"Cost basis: {cb:.2f}; Market value: {mv:.2f}.",
    ]
    # Risk guidance
    if pnl_pct <= -5:
        bullets.append("Drawdown exceeds 5% — consider risk mitigation.")
    elif pnl_pct >= 5:
        bullets.append("Gain exceeds 5% — consider partial profit-taking if thesis weakens.")
    return bullets