from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .schemas import (
    PositionIn,
    PositionOut,
    PortfolioResponse,
    PortfolioSummary,
    AnalysisItem,
    AnalysisResponse,
    RecommendationSummary,
    HealthResponse,
)
from .services.prices import latest_prices_by_ticker, price_history, PORTFOLIO_FILE
from .services.insights import latest_explanations_by_ticker, EXPLANATIONS_FILE
from .services.analytics import (
    classify_recommendation,
    sentiment_score,
    technical_bullets,
    fundamental_bullets,
)
from .utils import get_logger


logger = get_logger("Backend")

app = FastAPI(title="Sentiment Portfolio Analyst Backend", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# In-memory positions store (no auth)
POSITIONS: Dict[str, Dict] = {}


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        pipeline_running=True,  # Pathway pipeline runs independently; assume active if files exist
        portfolio_file_present=Path(PORTFOLIO_FILE).exists(),
        explanations_file_present=Path(EXPLANATIONS_FILE).exists(),
    )


@app.get("/positions", response_model=PortfolioResponse)
def list_positions() -> PortfolioResponse:
    prices = latest_prices_by_ticker()
    items: List[PositionOut] = []
    for t, pos in POSITIONS.items():
        current = float(prices.get(t, {}).get("price", 0.0))
        change_pct = float(prices.get(t, {}).get("change_percent", 0.0))
        shares = int(pos.get("shares", 0))
        buy = float(pos.get("buy_price", 0.0))
        total_value = current * shares
        gain_loss = (current - buy) * shares
        gain_loss_percent = ((current - buy) / buy * 100.0) if buy > 0 else 0.0
        rec = classify_recommendation(current, buy, change_pct)
        items.append(
            PositionOut(
                ticker=t,
                shares=shares,
                buy_price=buy,
                current_price=current,
                total_value=total_value,
                gain_loss=gain_loss,
                gain_loss_percent=gain_loss_percent,
                recommendation=rec,
            )
        )
    return PortfolioResponse(items=items)


@app.post("/positions", response_model=PositionOut)
def add_position(payload: PositionIn) -> PositionOut:
    t = payload.ticker.upper().strip()
    POSITIONS[t] = {"shares": payload.shares, "buy_price": payload.buy_price}
    prices = latest_prices_by_ticker()
    current = float(prices.get(t, {}).get("price", 0.0))
    change_pct = float(prices.get(t, {}).get("change_percent", 0.0))
    shares = payload.shares
    total_value = current * shares
    gain_loss = (current - payload.buy_price) * shares
    gain_loss_percent = ((current - payload.buy_price) / payload.buy_price * 100.0) if payload.buy_price > 0 else 0.0
    rec = classify_recommendation(current, payload.buy_price, change_pct)
    return PositionOut(
        ticker=t,
        shares=shares,
        buy_price=payload.buy_price,
        current_price=current,
        total_value=total_value,
        gain_loss=gain_loss,
        gain_loss_percent=gain_loss_percent,
        recommendation=rec,
    )


@app.put("/positions/{ticker}", response_model=PositionOut)
def update_position(ticker: str, payload: PositionIn) -> PositionOut:
    t = ticker.upper().strip()
    if t not in POSITIONS:
        raise HTTPException(status_code=404, detail="Position not found")
    POSITIONS[t] = {"shares": payload.shares, "buy_price": payload.buy_price}
    prices = latest_prices_by_ticker()
    current = float(prices.get(t, {}).get("price", 0.0))
    change_pct = float(prices.get(t, {}).get("change_percent", 0.0))
    shares = payload.shares
    total_value = current * shares
    gain_loss = (current - payload.buy_price) * shares
    gain_loss_percent = ((current - payload.buy_price) / payload.buy_price * 100.0) if payload.buy_price > 0 else 0.0
    rec = classify_recommendation(current, payload.buy_price, change_pct)
    return PositionOut(
        ticker=t,
        shares=shares,
        buy_price=payload.buy_price,
        current_price=current,
        total_value=total_value,
        gain_loss=gain_loss,
        gain_loss_percent=gain_loss_percent,
        recommendation=rec,
    )


@app.delete("/positions/{ticker}")
def delete_position(ticker: str) -> dict:
    t = ticker.upper().strip()
    POSITIONS.pop(t, None)
    return {"ok": True}


@app.get("/portfolio/summary", response_model=PortfolioSummary)
def portfolio_summary() -> PortfolioSummary:
    prices = latest_prices_by_ticker()
    total_value = 0.0
    total_cost = 0.0
    for t, pos in POSITIONS.items():
        shares = pos.get("shares", 0)
        buy = pos.get("buy_price", 0.0)
        current = float(prices.get(t, {}).get("price", 0.0))
        total_value += current * shares
        total_cost += buy * shares
    gain = total_value - total_cost
    gain_pct = (gain / total_cost * 100.0) if total_cost > 0 else 0.0
    return PortfolioSummary(
        total_portfolio_value=total_value,
        total_cost_basis=total_cost,
        total_gain_loss=gain,
        total_gain_loss_percent=gain_pct,
    )


@app.get("/analysis/insights", response_model=AnalysisResponse)
def insights() -> AnalysisResponse:
    prices = latest_prices_by_ticker()
    explanations = latest_explanations_by_ticker()
    items: List[AnalysisItem] = []
    counts = {"BUY": 0, "HOLD": 0, "SELL": 0}
    # Drive analysis by positions; if empty, use tickers available in prices
    tickers = list(POSITIONS.keys()) or list(prices.keys())
    for t in tickers:
        pinfo = prices.get(t, {"price": 0.0, "change_percent": 0.0})
        current = float(pinfo.get("price", 0.0))
        change_pct = float(pinfo.get("change_percent", 0.0))
        shares = int(POSITIONS.get(t, {}).get("shares", pinfo.get("shares", 0)))
        buy = float(POSITIONS.get(t, {}).get("buy_price", 0.0))
        rec = classify_recommendation(current, buy, change_pct)
        counts[rec] = counts.get(rec, 0) + 1
        score, label = sentiment_score(change_pct)
        prices_hist = price_history(t, max_points=20)
        tech = technical_bullets(prices_hist)
        fund = fundamental_bullets(current, buy, shares)
        news = []
        if explanations.get(t):
            news.append(explanations[t])
        items.append(
            AnalysisItem(
                ticker=t,
                current_price=current,
                change_percent=change_pct,
                sentiment_score=score,
                sentiment_label=label,
                recommendation=rec,
                explanation=explanations.get(t),
                technical=tech,
                fundamental=fund,
                news_summary=news,
            )
        )
    return AnalysisResponse(summary_counts=counts, items=items)


@app.get("/recommendations/summary", response_model=RecommendationSummary)
def recommendations_summary() -> RecommendationSummary:
    res = insights()
    counts = res.summary_counts
    return RecommendationSummary(buy=counts.get("BUY", 0), hold=counts.get("HOLD", 0), sell=counts.get("SELL", 0))


@app.get("/prices/latest")
def prices_latest() -> Dict[str, dict]:
    return latest_prices_by_ticker()


@app.get("/tickers")
def tickers() -> List[str]:
    prices = latest_prices_by_ticker()
    base = list(POSITIONS.keys()) or list(prices.keys())
    return sorted(set(base))