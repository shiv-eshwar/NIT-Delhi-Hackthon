import json
from pathlib import Path
import pandas as pd


def write_jsonl(path: Path, rows: list[dict]):
    path.write_text("\n".join(json.dumps(r) for r in rows))


def test_load_jsonlines(tmp_path):
    fp = tmp_path / "sample.jsonl"
    rows = [
        {"ticker": "AAPL", "price": 100.0, "market_value": 1000.0, "change_percent": 1.0},
        {"ticker": "MSFT", "price": 200.0, "market_value": 800.0, "change_percent": -0.5},
    ]
    write_jsonl(fp, rows)
    df = pd.read_json(fp, lines=True)
    assert set(df["ticker"]) == {"AAPL", "MSFT"}