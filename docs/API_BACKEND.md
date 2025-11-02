# Backend API and Image Mapping

This document maps the visual reference sections to the implemented FastAPI endpoints and describes data flows, algorithms, and setup instructions.

## Visual Sections → Endpoints

- Portfolio Table (positions, P&L, totals)
  - `GET /positions` — list in-memory positions
  - `POST /positions` — add or update a position `{ticker, shares, buy_price}`
  - `DELETE /positions/{ticker}` — remove a position
  - `GET /portfolio/summary` — portfolio totals, P&L, allocations

- Market Prices and Analytics
  - `GET /prices/latest` — latest price per ticker from Pathway sink `live_portfolio_output.jsonl`
  - `GET /prices/tickers` — tickers available in the sink

- AI Insights and Recommendations
  - `GET /analysis/insights` — per-ticker insights and recommendation summary read from `agent_explanations_output.jsonl` and enriched by analytics module

- Health
  - `GET /health` — basic service status

## Data Flows

- Pathway Pipeline (`app.py`) writes sinks:
  - `live_portfolio_output.jsonl` — live prices and market values
  - `agent_explanations_output.jsonl` — agent insights and explanations

- Backend Services read sinks:
  - `backend/services/prices.py` — parses latest prices and simple history
  - `backend/services/insights.py` — parses latest insights

- Backend Analytics:
  - `backend/services/analytics.py` — classifies BUY/HOLD/SELL, computes sentiment, generates technical and fundamental bullets

- In-memory Persistence:
  - Positions stored in `backend/main.py` (`POSITIONS` dict) — no authentication, aligns with hackathon requirement

## Algorithms Implemented

- Recommendation classification: thresholding change percent and price vs buy_price
- Sentiment scoring: normalized recent change percent
- Technical bullets: momentum and trend heuristics
- Fundamental bullets: placeholder heuristics derived from price context

## Setup Instructions

1. Install dependencies:
   - `python3 -m pip install -r sentient-portfolio-analyst/requirements.txt`

2. Start Pathway pipeline (produces streaming sinks):
   - `cd sentient-portfolio-analyst`
   - `python3 app.py`

3. Start FastAPI backend:
   - `cd sentient-portfolio-analyst`
   - `uvicorn backend.main:app --reload`

4. Run tests:
   - `cd /Users/salankormocha/Desktop/OCT`
   - `pytest -q sentient-portfolio-analyst/tests`

## Response Formats

- Positions (`GET /positions`): `{ items: [ {ticker, shares, buy_price} ] }`
- Portfolio Summary (`GET /portfolio/summary`): totals and per-ticker allocations with P&L
- Latest Prices (`GET /prices/latest`): array of `{ticker, price, market_value, change_percent}`
- Insights (`GET /analysis/insights`): `{ items: [ {ticker, insight, recommendation} ], summary_counts }`

## Notes

- Endpoints intentionally match the UI’s functional components and data expectations from the visual reference.
- No authentication layers are implemented; all data is ephemeral and in-memory.