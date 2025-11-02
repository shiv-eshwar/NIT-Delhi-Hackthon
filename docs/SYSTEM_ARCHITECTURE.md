# System Architecture

This document outlines the end-to-end architecture of the Sentient Portfolio Analyst solution built with Pathway and Streamlit.

## Overview
- Streaming connectors ingest live market prices (Alpha Vantage) and financial news (Tavily).
- A simulated portfolio replay maintains current holdings in real time.
- News is embedded and indexed in a live RAG document store.
- An advisor agent answers per-ticker queries using current holdings and contextual news.
- Outputs stream to JSONL sinks, consumed by a Streamlit dashboard.

## Diagram (Mermaid)
```mermaid
flowchart LR
    subgraph Ingestion
        AV[Alpha Vantage Connector] --> P[Prices Table]
        TV[Tavily News Connector] --> N[News Table]
        CSV[Portfolio Replay] --> T[Transactions]
    end

    T --> H[Holdings]
    P --> H
    N --> DS[(DocumentStore)]
    DS --> AG[Advisor Agent]
    H --> AG
    AG --> EX[Explanations Sink]
    H --> LP[Portfolio Sink]

    EX --> UI[Streamlit Dashboard]
    LP --> UI
```

## Components
- `AlphaVantageConnector`: Polls `GLOBAL_QUOTE` for configured tickers.
- `TavilyNewsConnector`: Searches curated domains for ticker-related news; deduplicates on URL.
- `DocumentStore`: Vector index built with OpenAI embeddings and KNN factory (`BruteForce` by default, optional `HNSW`).
- `Advisor Agent`: RAG question-answerer producing short, grounded explanations per ticker.
- Sinks: `live_portfolio_output.jsonl`, `agent_explanations_output.jsonl` for decoupled integration.
- UI: Streamlit dashboard with tabs for Portfolio, AI Insights, and Analytics.

## Security & Keys
- Keys stored in environment variables loaded via `.env` in development.
- No secrets in code or logs; missing keys cause connectors to idle safely.

## Scalability
- Switch indexer via env var `INDEXER=brute|hnsw` (uses HNSW if available).
- Decoupled sinks simplify horizontal scaling (multiple UI instances read the same outputs).
- Tunable poll intervals: `PRICE_POLL_INTERVAL_SEC`, `NEWS_POLL_INTERVAL_SEC`.