import os
import time
import pandas as pd
import streamlit as st
import plotly.express as px
import time
import os
import requests
from dotenv import load_dotenv
from ui_utils import ensure_ticker_column, safe_latest_by_ticker

load_dotenv()
st.set_page_config(page_title="Sentient Portfolio Analyst", layout="wide")
st.title("🔥 Sentient Portfolio Analyst")
st.subheader("Real-Time AI Investment Copilot")

# --- File Paths ---
PORTFOLIO_FILE = "live_portfolio_output.jsonl"
EXPLANATIONS_FILE = "agent_explanations_output.jsonl"

# --- Sidebar Controls & User Portfolio Builder ---
st.sidebar.header("Controls")
# Refresh interval control in minutes (5–40), applied as seconds in loop
refresh_minutes = st.sidebar.slider("Refresh rate (minutes)", 5, 40, 5, 1)
refresh_rate_seconds = int(refresh_minutes * 60)

# Initialize user-managed portfolio in session state
if "user_positions" not in st.session_state:
    st.session_state["user_positions"] = {}

with st.sidebar.expander("Add position", expanded=True):
    with st.form(key="add_position_form"):
        in_ticker = st.text_input("Ticker", value="AAPL").strip().upper()
        in_shares = st.number_input("Shares", min_value=1, value=10)
        in_buy_price = st.number_input("Buy price ($)", min_value=0.0, value=100.0, format="%.2f")
        submitted = st.form_submit_button("Add / Update")
        if submitted and in_ticker:
            st.session_state["user_positions"][in_ticker] = {
                "shares": int(in_shares),
                "buy_price": float(in_buy_price),
            }

with st.sidebar.expander("Manage positions"):
    # Show a compact summary and allow clearing all
    if st.session_state["user_positions"]:
        summary = pd.DataFrame([
            {"Ticker": t, "Shares": v["shares"], "Buy Price": v["buy_price"]}
            for t, v in st.session_state["user_positions"].items()
        ])
        st.dataframe(summary, use_container_width=True, height=180)
        if st.button("Clear portfolio"):
            st.session_state["user_positions"] = {}
    else:
        st.info("No positions yet. Add some above.")

default_tickers = ["AAPL", "MSFT", "NVDA", "GOOGL", "TSLA"]
available_tickers = sorted(set(default_tickers) | set(st.session_state["user_positions"].keys()))
visible_default = list(st.session_state["user_positions"].keys()) or default_tickers
visible_tickers = st.sidebar.multiselect("Visible tickers", options=available_tickers, default=visible_default)
show_charts = st.sidebar.checkbox("Show charts", value=True)
theme_choice = st.sidebar.selectbox("Theme", ["Light", "Dark"])  # Display-only toggle

# --- Health / Timeout Config ---
MAX_WAIT_SECONDS = 30.0
STATUS = {"portfolio": "unknown", "explanations": "unknown"}

# --- Page Layout Placeholders ---
tab_portfolio, tab_insights, tab_analytics = st.tabs(["Portfolio", "AI Insights", "Analytics"])
with tab_portfolio:
    st.header("Live Portfolio Holdings")
    portfolio_placeholder = st.empty()
with tab_insights:
    st.header("Live AI Analyst Reasoning")
    explanations_placeholder = st.empty()
with tab_analytics:
    st.header("Portfolio Analytics")
    analytics_placeholder = st.empty()


# --- Helper Functions ---
def load_data(file_path: str) -> pd.DataFrame:
    if not os.path.exists(file_path):
        return pd.DataFrame()
    try:
        return pd.read_json(file_path, lines=True)
    except ValueError:
        return pd.DataFrame()


@st.cache_data(ttl=60)
def fetch_price_av(symbol: str, api_key: str) -> float | None:
    if not api_key:
        return None
    try:
        url = (
            f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={api_key}"
        )
        r = requests.get(url, timeout=10)
        j = r.json()
        p = j.get("Global Quote", {}).get("05. price")
        return float(p) if p else None
    except Exception:
        return None


def file_age_seconds(file_path: str) -> float:
    if not os.path.exists(file_path):
        return float("inf")
    try:
        return max(0.0, time.time() - os.path.getmtime(file_path))
    except OSError:
        return float("inf")


def latest_by_ticker(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df
    # Standardize/validate ticker column before deduping
    df2, status = ensure_ticker_column(df)
    keep_cols = [c for c in df2.columns if c not in {"time", "diff"}]
    if status.get("has_ticker") != "yes":
        # Log/print a warning and return pruned dataframe to avoid KeyError.
        print("Warning: 'ticker' column not found, available columns are:", list(df2.columns))
        return df2[keep_cols]
    latest_df = df2[keep_cols].drop_duplicates(subset=["ticker"], keep="last")
    return latest_df


def display_portfolio(df: pd.DataFrame):
    if df.empty:
        age = file_age_seconds(PORTFOLIO_FILE)
        if age == float("inf"):
            STATUS["portfolio"] = "missing"
            st.error("No portfolio data file detected. Backend may not be running or hasn’t written yet.")
        elif age > MAX_WAIT_SECONDS:
            STATUS["portfolio"] = "stale"
            st.warning(f"Portfolio data is stale (last update {int(age)}s ago). Retrying...")
        else:
            STATUS["portfolio"] = "loading"
            st.info(f"Waiting for portfolio data (last update {int(age)}s ago)...")
        # If user provided positions, still show them with buy price only
        if not st.session_state["user_positions"]:
            return
    latest_df = latest_by_ticker(df)
    if "ticker" not in latest_df.columns:
        # Provide clear UI and console hints about data shape issues
        st.warning(
            f"'ticker' column not found. Available columns: {list(latest_df.columns)}. Please check data sources and preprocessing."
        )
        print("Warning: 'ticker' column not found, available columns are:", list(latest_df.columns))
        latest_df_indexed = pd.DataFrame(columns=["ticker"])  # empty fallback
    else:
        latest_df_indexed = latest_df.set_index("ticker")

    # Build user-oriented portfolio view if positions exist
    if st.session_state["user_positions"]:
        rows = []
        ALPHA_KEY = os.environ.get("ALPHA_VANTAGE_API_KEY", "")
        for tkr, pos in st.session_state["user_positions"].items():
            if tkr not in visible_tickers:
                continue
            current_price = None
            if tkr in latest_df_indexed.index:
                try:
                    current_price = float(latest_df_indexed.loc[tkr, "price"])  # from stream
                except Exception:
                    current_price = None
            if current_price is None:
                current_price = fetch_price_av(tkr, ALPHA_KEY)

            shares = pos["shares"]
            buy_price = pos["buy_price"]
            market_value = (current_price or 0.0) * shares
            cost_basis = buy_price * shares
            unrealized_pl = market_value - cost_basis
            pnl_percent = ((current_price - buy_price) / buy_price * 100.0) if current_price else 0.0
            rows.append({
                "ticker": tkr,
                "shares": shares,
                "price": current_price or buy_price,
                "market_value": market_value,
                "buy_price": buy_price,
                "cost_basis": cost_basis,
                "unrealized_pl": unrealized_pl,
                "pnl_percent": pnl_percent,
            })
        display_df = pd.DataFrame(rows)
        if display_df.empty:
            st.warning("No data for selected tickers.")
            return
        # Guard against missing ticker in display_df (should always exist here)
        if "ticker" in display_df.columns:
            display_df = display_df.set_index("ticker")
        else:
            st.error("Internal error: computed display data is missing 'ticker' column.")
        st.dataframe(
            display_df,
            column_config={
                "shares": st.column_config.NumberColumn("Shares", format="%d"),
                "price": st.column_config.NumberColumn("Current Price", format="$%.2f"),
                "market_value": st.column_config.NumberColumn("Market Value", format="$%.2f"),
                "buy_price": st.column_config.NumberColumn("Buy Price", format="$%.2f"),
                "cost_basis": st.column_config.NumberColumn("Cost Basis", format="$%.2f"),
                "unrealized_pl": st.column_config.NumberColumn("Unrealized P&L", format="$%.2f"),
                "pnl_percent": st.column_config.NumberColumn("P&L %", format="%.2f%%"),
            },
            use_container_width=True,
        )
    else:
        # Fallback to pipeline holdings if user hasn't added positions yet
        if "ticker" not in latest_df.columns:
            st.error("Portfolio data is missing 'ticker'; cannot show pipeline holdings. Please check the data source.")
            return
        latest_df_indexed = latest_df.set_index("ticker")
        latest_df_indexed = latest_df_indexed[latest_df_indexed.index.isin(visible_tickers)]
        if latest_df_indexed.empty:
            st.warning("No data for selected tickers.")
            return
        st.dataframe(
            latest_df_indexed,
            column_config={
                "shares": st.column_config.NumberColumn("Shares", format="%d"),
                "price": st.column_config.NumberColumn("Price", format="$%.2f"),
                "market_value": st.column_config.NumberColumn("Market Value", format="$%.2f"),
                "change_percent": st.column_config.NumberColumn("24h Change", format="%.2f%%"),
            },
            use_container_width=True,
        )


def display_explanations(df: pd.DataFrame):
    if df.empty:
        age = file_age_seconds(EXPLANATIONS_FILE)
        if age == float("inf"):
            STATUS["explanations"] = "missing"
            st.error("No AI insights file detected. Backend agent may be disabled or failing.")
        elif age > MAX_WAIT_SECONDS:
            STATUS["explanations"] = "stale"
            st.warning(f"AI insights are stale (last update {int(age)}s ago). Retrying...")
        else:
            STATUS["explanations"] = "loading"
            st.info(f"Waiting for AI insights (last update {int(age)}s ago)...")
        return
    # Standardize ticker column and guard against missing 'ticker'
    df2, status = ensure_ticker_column(df)
    if status.get("has_ticker") != "yes":
        st.warning(
            f"AI insights are missing 'ticker' column. Available columns: {list(df2.columns)}. Unable to show per-ticker explanations."
        )
        return
    latest_explanations = df2.drop_duplicates(subset=["ticker"], keep="last")
    latest_explanations = latest_explanations[latest_explanations["ticker"].isin(visible_tickers)]
    for _, row in latest_explanations.iterrows():
        st.markdown(f"**{row['ticker']}**")
        st.success(row.get("explanation", "No explanation available."))
        st.divider()


def display_analytics(df: pd.DataFrame):
    if df.empty:
        st.info("Waiting for analytics data...")
        return
    latest_df_raw = latest_by_ticker(df)
    if "ticker" not in latest_df_raw.columns:
        st.warning(
            f"'ticker' column not found. Available columns: {list(latest_df_raw.columns)}. Analytics will fall back to user positions."
        )
    else:
        latest_df_raw = latest_df_raw.set_index("ticker")

    # Prefer user-managed positions when available
    if st.session_state["user_positions"]:
        rows = []
        for tkr, pos in st.session_state["user_positions"].items():
            if tkr not in visible_tickers:
                continue
            price = None
            if "ticker" in latest_df_raw.columns:
                # If not set-indexed due to missing ticker, skip lookup
                pass
            else:
                if tkr in latest_df_raw.index:
                    try:
                        price = float(latest_df_raw.loc[tkr, "price"])  # from stream
                    except Exception:
                        price = None
            shares = pos["shares"]
            buy_price = pos["buy_price"]
            mv = (price or buy_price) * shares
            pnl_pct = ((price - buy_price) / buy_price * 100.0) if price else 0.0
            rows.append({"ticker": tkr, "market_value": mv, "pnl_percent": pnl_pct})
        latest_df = pd.DataFrame(rows)
        if latest_df.empty:
            st.warning("No data for selected tickers.")
            return
    else:
        if "ticker" not in latest_df_raw.columns:
            st.error("Analytics data is missing 'ticker'; cannot show pipeline holdings analysis.")
            return
        latest_df = latest_df_raw.reset_index()
        latest_df = latest_df[latest_df["ticker"].isin(visible_tickers)]
        if latest_df.empty:
            st.warning("No data for selected tickers.")
            return

    # Summary metrics
    total_value = latest_df["market_value"].sum()
    avg_change = latest_df["pnl_percent"].mean() if "pnl_percent" in latest_df.columns else latest_df["change_percent"].mean()

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Market Value", f"${total_value:,.2f}")
    c2.metric("Average 24h Change", f"{avg_change:.2f}%")
    c3.metric("Positions", f"{len(latest_df)} tickers")

    if show_charts:
        # Distribution of market value by ticker
        fig = px.bar(latest_df, x="ticker", y="market_value", title="Market Value by Ticker", text="market_value")
        fig.update_traces(texttemplate="$%{text:.2s}", textposition="outside")
        fig.update_layout(margin=dict(l=0, r=0, t=40, b=0))
        # Use a unique key to avoid StreamlitDuplicateElementId within the loop
        unique_key = f"analytics_market_value_bar_{int(time.time()*1000)}"
        st.plotly_chart(fig, use_container_width=True, key=unique_key)


# --- Main App Loop ---
while True:
    # Clear previous iteration contents to prevent element duplication
    portfolio_placeholder.empty()
    explanations_placeholder.empty()
    analytics_placeholder.empty()

    portfolio_df = load_data(PORTFOLIO_FILE)
    explanations_df = load_data(EXPLANATIONS_FILE)

    # Status banner at top
    status_port = STATUS.get("portfolio", "unknown")
    status_ai = STATUS.get("explanations", "unknown")
    with st.container():
        if status_port in {"missing", "stale"} or status_ai in {"missing", "stale"}:
            st.warning(
                "Data sources not ready. Ensure the backend is running (python3 app.py) and API keys are set."
            )

    with tab_portfolio:
        with portfolio_placeholder.container():
            display_portfolio(portfolio_df)

    with tab_insights:
        with explanations_placeholder.container():
            display_explanations(explanations_df)

    with tab_analytics:
        with analytics_placeholder.container():
            display_analytics(portfolio_df)

    time.sleep(refresh_rate_seconds)