# API Documentation

The application uses file-based streaming sinks for secure, decoupled integration between the backend pipeline and the frontend UI.

## Sinks
- `live_portfolio_output.jsonl`
  - Schema: `{ ticker: str, shares: int, price: float, market_value: float, change_percent: float }`
  - Semantics: One line per update; deduplicate by `ticker` when displaying.
- `agent_explanations_output.jsonl`
  - Schema: `{ ticker: str, explanation: str }`
  - Semantics: One line per agent response; deduplicate by `ticker` when displaying.

## Environment Variables
- `ALPHA_VANTAGE_API_KEY`
- `TAVILY_API_KEY`
- `OPENAI_API_KEY`
- `TICKERS` (comma-separated tickers)
- `PRICE_POLL_INTERVAL_SEC` (seconds)
- `NEWS_POLL_INTERVAL_SEC` (seconds)
- `INDEXER` (`brute` or `hnsw`)

## Connectors
- `AlphaVantageConnector._fetch_quote(symbol) -> dict|None`
  - Calls Alpha Vantage `GLOBAL_QUOTE` endpoint.
  - Returns `{ ticker, price, change_percent, timestamp }` on success.
- `TavilyNewsConnector._fetch_news(symbol)`
  - Queries Tavily with curated domains and deduplicates by URL.
  - Emits `{ url, ticker, content, source, timestamp }` via `next()`.

## Agent
- `BaseRAGQuestionAnswerer` configured with:
  - Embeddings: `OpenAIEmbedder` (uses `OPENAI_API_KEY`).
  - Indexer: `DocumentStore` with KNN factory (BruteForce or HNSW).
  - `prompt_template` and `search_topk` control.

## Errors & Retries
- Network errors are logged; connector loops continue gracefully.
- Missing keys disable external polling with clear logs and no crashes.