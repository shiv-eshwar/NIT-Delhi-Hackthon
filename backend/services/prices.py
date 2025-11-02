from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import pandas as pd

from ..utils import get_logger, resolve_repo_file


logger = get_logger("PriceService")

# Default to the Pathway JSONL sink used by the pipeline
PORTFOLIO_FILE = resolve_repo_file("live_portfolio_output.jsonl")


def _read_jsonl(path: Path) -> List[dict]:
    if not path.exists():
        logger.warning("Portfolio JSONL not found at %s", path)
        return []
    records: List[dict] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except Exception:
                # Skip malformed lines but keep going
                continue
    return records


def latest_prices_by_ticker() -> Dict[str, dict]:
    """Return latest price info per ticker from the JSONL portfolio sink.

    Output schema: {ticker: {"price": float, "change_percent": float, "shares": int}}
    """
    rows = _read_jsonl(PORTFOLIO_FILE)
    if not rows:
        return {}
    df = pd.DataFrame(rows)
    keep_cols = [c for c in df.columns if c not in {"time", "diff"}]
    df = df[keep_cols]
    # Drop duplicates keeping the last occurrence per ticker
    latest_df = df.drop_duplicates(subset=["ticker"], keep="last")
    result: Dict[str, dict] = {}
    for _, r in latest_df.iterrows():
        result[str(r["ticker"]) ] = {
            "price": float(r.get("price", 0.0)),
            "change_percent": float(r.get("change_percent", 0.0)),
            "shares": int(r.get("shares", 0)),
        }
    return result


def price_history(ticker: str, max_points: int = 20) -> List[float]:
    """Return recent price history for a ticker from the JSONL file (latest first)."""
    rows = _read_jsonl(PORTFOLIO_FILE)
    if not rows:
        return []
    df = pd.DataFrame(rows)
    df = df[df["ticker"] == ticker]
    if df.empty:
        return []
    prices = list(df["price"].astype(float).tail(max_points))
    return prices