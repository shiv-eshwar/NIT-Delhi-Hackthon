import pandas as pd

from ui_utils import ensure_ticker_column, safe_latest_by_ticker


def test_ensure_ticker_column_with_ticker():
    df = pd.DataFrame({"ticker": ["AAPL", "MSFT"], "price": [100.0, 200.0]})
    out, status = ensure_ticker_column(df)
    assert status["has_ticker"] == "yes"
    assert status["renamed_from"] is None
    assert list(out.columns) == ["ticker", "price"]


def test_ensure_ticker_column_with_symbol():
    df = pd.DataFrame({"symbol": ["AAPL", "MSFT"], "price": [100.0, 200.0]})
    out, status = ensure_ticker_column(df)
    assert status["has_ticker"] == "yes"
    assert status["renamed_from"] == "symbol"
    assert "ticker" in out.columns and "symbol" not in out.columns


def test_ensure_ticker_column_missing_all():
    df = pd.DataFrame({"name": ["AAPL", "MSFT"], "price": [100.0, 200.0]})
    out, status = ensure_ticker_column(df)
    assert status["has_ticker"] == "no"
    assert status["renamed_from"] is None
    assert list(out.columns) == ["name", "price"]


def test_safe_latest_by_ticker_dedup_works():
    df = pd.DataFrame(
        {
            "ticker": ["AAPL", "AAPL", "MSFT"],
            "price": [100.0, 101.0, 200.0],
            "time": [1, 2, 3],
        }
    )
    out = safe_latest_by_ticker(df)
    # 'time' removed; latest per ticker retained
    assert set(out["ticker"]) == {"AAPL", "MSFT"}
    assert "time" not in out.columns


def test_safe_latest_by_ticker_handles_missing_ticker():
    df = pd.DataFrame({"name": ["AAPL", "MSFT"], "price": [100.0, 200.0], "time": [1, 2]})
    out = safe_latest_by_ticker(df)
    # Returns pruned df without raising error
    assert list(out.columns) == ["name", "price"]