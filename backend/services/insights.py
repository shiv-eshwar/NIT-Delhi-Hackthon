from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from ..utils import get_logger, resolve_repo_file


logger = get_logger("InsightsService")

EXPLANATIONS_FILE = resolve_repo_file("agent_explanations_output.jsonl")


def _read_jsonl(path: Path) -> List[dict]:
    if not path.exists():
        logger.warning("Explanations JSONL not found at %s", path)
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
                continue
    return records


def latest_explanations_by_ticker() -> Dict[str, str]:
    rows = _read_jsonl(EXPLANATIONS_FILE)
    if not rows:
        return {}
    # last-write-wins per ticker
    by_ticker: Dict[str, str] = {}
    for row in rows:
        t = str(row.get("ticker"))
        exp = str(row.get("explanation", ""))
        if not t:
            continue
        by_ticker[t] = exp
    return by_ticker