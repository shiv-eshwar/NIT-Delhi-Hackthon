from pathlib import Path
import os
import sys
from fastapi.testclient import TestClient

# Ensure repo root is on sys.path for package imports
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.main import app, POSITIONS
from backend.services import prices as price_service
from backend.services import insights as insights_service


def setup_module(module):
    # Point services to test data files
    base = Path(__file__).resolve().parent / "data"
    price_service.PORTFOLIO_FILE = base / "test_live_portfolio_output.jsonl"
    insights_service.EXPLANATIONS_FILE = base / "test_agent_explanations_output.jsonl"


client = TestClient(app)


def test_health_endpoint():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"


def test_positions_crud_and_summary():
    POSITIONS.clear()
    # Add positions resembling the UI table
    r1 = client.post("/positions", json={"ticker": "AAPL", "shares": 10, "buy_price": 150.0})
    r2 = client.post("/positions", json={"ticker": "GOOGL", "shares": 5, "buy_price": 140.0})
    r3 = client.post("/positions", json={"ticker": "TSLA", "shares": 8, "buy_price": 250.0})
    assert r1.status_code == 200 and r2.status_code == 200 and r3.status_code == 200

    # List positions
    rr = client.get("/positions")
    assert rr.status_code == 200
    items = rr.json()["items"]
    assert len(items) == 3
    # Check structure
    assert {i["ticker"] for i in items} == {"AAPL", "GOOGL", "TSLA"}

    # Summary
    sm = client.get("/portfolio/summary").json()
    assert "total_portfolio_value" in sm
    assert "total_cost_basis" in sm


def test_insights_endpoint():
    # Ensure there is at least one position
    if not POSITIONS:
        client.post("/positions", json={"ticker": "AAPL", "shares": 10, "buy_price": 150.0})
    r = client.get("/analysis/insights")
    assert r.status_code == 200
    data = r.json()
    assert "items" in data and isinstance(data["items"], list)
    tickers = {item["ticker"] for item in data["items"]}
    assert "AAPL" in tickers
    # Recommendation counts present
    counts = data["summary_counts"]
    assert set(counts.keys()) == {"BUY", "HOLD", "SELL"}