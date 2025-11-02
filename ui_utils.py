import pandas as pd
from typing import Dict, Tuple


def ensure_ticker_column(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, str | None]]:
    """
    Ensure the dataframe has a 'ticker' column.

    - If 'ticker' exists, return df unchanged.
    - If 'symbol' exists, rename it to 'ticker'.
    - Otherwise, return df unchanged and indicate missing ticker.

    Returns: (updated_df, status)
    status keys:
      - has_ticker: 'yes' | 'no'
      - renamed_from: original column name if renamed (e.g., 'symbol') or None
    """
    cols = list(df.columns)
    if "ticker" in cols:
        return df, {"has_ticker": "yes", "renamed_from": None}
    if "symbol" in cols:
        updated = df.rename(columns={"symbol": "ticker"})
        return updated, {"has_ticker": "yes", "renamed_from": "symbol"}
    return df, {"has_ticker": "no", "renamed_from": None}


def safe_latest_by_ticker(df: pd.DataFrame) -> pd.DataFrame:
    """
    Drop duplicates keeping the latest record per ticker, safely handling
    missing 'ticker' by returning the dataframe unchanged.
    """
    if df.empty:
        return df
    df2, status = ensure_ticker_column(df)
    keep_cols = [c for c in df2.columns if c not in {"time", "diff"}]
    if status.get("has_ticker") != "yes":
        # Cannot group by ticker; return pruned dataframe to avoid KeyError.
        return df2[keep_cols]
    return df2[keep_cols].drop_duplicates(subset=["ticker"], keep="last")