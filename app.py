import os
import time
import json
import datetime
import logging
from typing import Optional, Dict, Any

import requests
import pathway as pw
from pathway.io.python import ConnectorSubject
from dotenv import load_dotenv

# --- Logging Configuration ---
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "app.log")),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("sentient-portfolio-analyst")


# --- Load environment ---
load_dotenv()

ALPHA_VANTAGE_API_KEY = os.environ.get("ALPHA_VANTAGE_API_KEY", "")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

def _env_or_default(name: str, default: str) -> str:
    val = os.environ.get(name)
    return val if val else default


# --- Config ---
DEFAULT_TICKERS = [t.strip() for t in _env_or_default("TICKERS", "AAPL,MSFT,NVDA,GOOGL,TSLA").split(",")]
TICKERS_TO_TRACK = DEFAULT_TICKERS
PRICE_POLL_INTERVAL_SEC = int(_env_or_default("PRICE_POLL_INTERVAL_SEC", "60"))
NEWS_POLL_INTERVAL_SEC = int(_env_or_default("NEWS_POLL_INTERVAL_SEC", "300"))
INDEXER_KIND = _env_or_default("INDEXER", "brute").lower()  # 'brute' | 'hnsw'


def build_prompt_vars(ticker: str, shares: int, mv: float, price: float, change: float) -> Dict[str, Any]:
    """Helper to build prompt variables for the advisor agent.

    Exposed at module level for unit testing and reuse.
    """
    return {
        "ticker": ticker,
        "shares": shares,
        "market_value": mv,
        "price": price,
        "change_percent": change,
    }


# --- Phase 1.1: Alpha Vantage Price Connector ---
class PriceSchema(pw.Schema):
    ticker: str = pw.column_definition(primary_key=True)
    price: float
    change_percent: float
    timestamp: str


class AlphaVantageConnector(ConnectorSubject):
    def __init__(self, tickers: list[str], api_key: str, poll_interval: int):
        super().__init__()
        self.tickers = tickers
        self.api_key = api_key
        self.poll_interval = poll_interval
        self.base_url = "https://www.alphavantage.co/query"
        self._log = logging.getLogger(self.__class__.__name__)

    def _fetch_quote(self, ticker: str) -> Optional[dict]:
        params = {"function": "GLOBAL_QUOTE", "symbol": ticker, "apikey": self.api_key}
        try:
            response = requests.get(self.base_url, params=params, timeout=20)
            response.raise_for_status()
            data = response.json().get("Global Quote", {})
            if not data:
                self._log.warning("No 'Global Quote' data for %s. Raw: %s", ticker, response.text[:200])
                return None

            price = float(data.get("05. price", 0.0))
            change_pct_raw = data.get("10. change percent", "0%")
            change_pct = float(str(change_pct_raw).replace("%", ""))
            return {
                "ticker": data.get("01. symbol", ticker),
                "price": price,
                "change_percent": change_pct,
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
        except Exception as e:
            self._log.error("Error fetching %s: %s", ticker, e)
            return None

    def run(self):
        self._log.info("Starting Alpha Vantage Connector...")
        if not self.api_key:
            self._log.error("ALPHA_VANTAGE_API_KEY is missing. Price connector will idle.")
        while True:
            self._log.info("[%s] Polling prices...", datetime.datetime.now())
            for ticker in self.tickers:
                quote_data = self._fetch_quote(ticker) if self.api_key else None
                if quote_data:
                    self.next(**quote_data)
                time.sleep(max(1, (self.poll_interval + 1) // max(1, len(self.tickers))))
            self._log.info("Price poll cycle complete.")


# --- Phase 1.2: Tavily News Connector ---
class NewsSchema(pw.Schema):
    url: str = pw.column_definition(primary_key=True)
    ticker: str
    content: str
    source: str
    timestamp: str


class TavilyNewsConnector(ConnectorSubject):
    def __init__(self, tickers: list[str], api_key: str, poll_interval: int):
        super().__init__()
        self.tickers = tickers
        self.poll_interval = poll_interval
        self.seen_urls = set()
        self.api_key = api_key
        self._log = logging.getLogger(self.__class__.__name__)
        try:
            from tavily import TavilyClient
            self.tavily = TavilyClient(api_key=api_key) if api_key else None
        except Exception as e:
            self._log.error("Failed to initialize Tavily client: %s", e)
            self.tavily = None

    def _fetch_news(self, ticker: str):
        if not self.tavily:
            return
        query = f"latest financial news and analysis for {ticker}"
        try:
            results = self.tavily.search(
                query=query,
                search_depth="advanced",
                max_results=5,
                include_domains=[
                    "reuters.com",
                    "bloomberg.com",
                    "wsj.com",
                    "finance.yahoo.com",
                    "seekingalpha.com",
                ],
            )
            for result in results.get("results", []):
                url = result.get("url")
                if url and url not in self.seen_urls:
                    self.seen_urls.add(url)
                    news_item = {
                        "url": url,
                        "ticker": ticker,
                        "content": result.get("content", ""),
                        "source": result.get("source", "unknown"),
                        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    }
                    self.next(**news_item)
        except Exception as e:
            self._log.error("[%s] Tavily error for %s: %s", datetime.datetime.now(), ticker, e)

    def run(self):
        self._log.info("Starting Tavily News Connector...")
        if not self.api_key:
            self._log.error("TAVILY_API_KEY is missing. News connector will idle.")
        while True:
            self._log.info("[%s] Polling for news...", datetime.datetime.now())
            for ticker in self.tickers:
                if self.api_key:
                    self._fetch_news(ticker)
                time.sleep(1)
            self._log.info("News poll cycle complete. Waiting %ss...", self.poll_interval)
            time.sleep(self.poll_interval)


# --- Phase 1.3: Simulated Portfolio Transactions ---
class PortfolioSchema(pw.Schema):
    timestamp: str
    ticker: str
    shares: int
    action: str


# --- Phase 2: Streaming Transformations & RAG Index ---
def setup_pipeline():
    logger.info("Initializing pipeline...")
    price_connector = AlphaVantageConnector(TICKERS_TO_TRACK, ALPHA_VANTAGE_API_KEY, PRICE_POLL_INTERVAL_SEC)
    news_connector = TavilyNewsConnector(TICKERS_TO_TRACK, TAVILY_API_KEY, NEWS_POLL_INTERVAL_SEC)

    live_prices = pw.io.python.read(
        price_connector,
        schema=PriceSchema,
        mode="streaming",
        autocommit_duration_ms=1000,
    )

    live_news = pw.io.python.read(
        news_connector,
        schema=NewsSchema,
        mode="streaming",
        autocommit_duration_ms=1000,
    )

    portfolio_transactions = pw.demo.replay_csv(
        "portfolio.csv",
        schema=PortfolioSchema,
        input_rate=0.5,
    ).select(pw.this.ticker, pw.this.shares)

    current_holdings = portfolio_transactions.groupby(pw.this.ticker).reduce(
        ticker=pw.this.ticker,
        shares=pw.reducers.sum(pw.this.shares),
    )

    live_portfolio = current_holdings.join(
        live_prices,
        current_holdings.ticker == live_prices.ticker,
    ).select(
        pw.this.ticker,
        pw.this.shares,
        pw.this.price,
        market_value=pw.this.shares * pw.this.price,
        change_percent=pw.this.change_percent,
    )

    advisor_agent = None
    try:
        from pathway.xpacks.llm.embedders import OpenAIEmbedder
        from pathway.xpacks.llm.document_store import DocumentStore
        from pathway.stdlib.indexing.nearest_neighbors import BruteForceKnnFactory
        try:
            from pathway.stdlib.indexing.nearest_neighbors import HnswKnnFactory
            HAS_HNSW = True
        except Exception:
            HAS_HNSW = False

        embedder = OpenAIEmbedder(
            api_key=OPENAI_API_KEY,
            model="text-embedding-3-small",
            retry_strategy=pw.udfs.ExponentialBackoffRetryStrategy(max_retries=3),
            cache_strategy=pw.udfs.DefaultCache(),
        )

        if INDEXER_KIND == "hnsw" and HAS_HNSW:
            indexer_factory = HnswKnnFactory(embedder=embedder)
            logger.info("[Pipeline] Using HNSW indexer.")
        else:
            indexer_factory = BruteForceKnnFactory(embedder=embedder)
            logger.info("[Pipeline] Using BruteForce indexer.")

        document_store = DocumentStore(
            docs=live_news.select(doc=pw.this.content, metadata=pw.this),
            retriever_factory=indexer_factory,
        )

        logger.info("[Pipeline] Live RAG index configured.")

        # --- Phase 3: Portfolio Advisor Agent ---
        from pathway.xpacks.llm.llms import OpenAIChat
        from pathway.xpacks.llm.question_answering import BaseRAGQuestionAnswerer

        chat_model = OpenAIChat(
            api_key=OPENAI_API_KEY,
            model="gpt-4o-mini",
            temperature=0.0,
            retry_strategy=pw.udfs.ExponentialBackoffRetryStrategy(max_retries=3),
            cache_strategy=pw.udfs.DefaultCache(),
        )

        PROMPT_TEMPLATE = (
            """
You are a Sentient Portfolio Analyst. Your job is to provide a concise, data-driven explanation
for the user's current portfolio position.

Use the provided LIVE DATA to form your analysis.
NEVER mention that you are an AI. Speak as a professional analyst.

**LIVE PORTFOLIO DATA:**
- Ticker: {ticker}
- Current Shares: {shares}
- Current Market Value: ${market_value:,.2f}
- Last Price: ${price:,.2f}
- 24h Change: {change_percent:,.2f}%

**LIVE NEWS CONTEXT (from the last 5 minutes):**
{context}

**Your Task:**
Write a 1-2 sentence "Portfolio Advisor" explanation.
- If the news context is empty, just report the market position.
- If news is available, synthesize it with the market data.
- State whether the position is bullish, bearish, or neutral based on the data.

**Analysis:**
"""
        )

        advisor_agent = BaseRAGQuestionAnswerer(
            llm=chat_model,
            indexer=document_store,
            prompt_template=PROMPT_TEMPLATE,
            search_topk=3,
        )
        logger.info('[Pipeline] "Portfolio Advisor" agent configured with RAG.')
    except Exception as e:
        logger.error("[Pipeline] LLM/RAG components unavailable (%s). Falling back to heuristic explanations.", e)
        advisor_agent = None

    agent_queries = live_portfolio.select(
        query=pw.this.ticker,
        prompt_vars=pw.apply(
            build_prompt_vars,
            pw.this.ticker,
            pw.this.shares,
            pw.this.market_value,
            pw.this.price,
            pw.this.change_percent,
        ),
    )

    if advisor_agent is not None:
        agent_explanations = agent_queries.select(
            ticker=pw.this.query,
            explanation=advisor_agent.answer_query(
                pw.this.query, prompt_vars=pw.this.prompt_vars
            ).result["response"],
        )
    else:
        def heuristic_explanation(ticker: str, change: float) -> str:
            sentiment = (
                "bullish" if change > 0.5 else "bearish" if change < -0.5 else "neutral"
            )
            return f"{ticker}: {sentiment} stance based on 24h change of {change:.2f}% (news context unavailable)."

        agent_explanations = live_portfolio.select(
            ticker=pw.this.ticker,
            explanation=pw.apply(heuristic_explanation, pw.this.ticker, pw.this.change_percent),
        )

    # --- Phase 4: Output Sinks ---
    pw.io.jsonlines.write(live_portfolio, "live_portfolio_output.jsonl")
    pw.io.jsonlines.write(agent_explanations, "agent_explanations_output.jsonl")
    logger.info("[Pipeline] Output sinks configured.")


def main():
    setup_pipeline()
    logger.info("Launching Pathway pipeline...")
    pw.run()


if __name__ == "__main__":
    main()