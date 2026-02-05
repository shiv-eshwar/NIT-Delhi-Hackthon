# Sentiment Portfolio Analyst

An end-to-end, streaming-native portfolio copilot featuring a Pathway pipeline and Streamlit dashboard. It ingests live market prices and financial news, maintains a stateful portfolio view, builds a RAG index, and generates grounded analyst explanations.

## Features
- Live market data ingestion (Alpha Vantage)
- Real-time financial news indexing (Tavily)
- Stateful portfolio aggregation and analytics (Pathway)
- RAG-grounded reasoning and concise explanations
- Elegant Streamlit dashboard with interactive controls
- Secure environment-based API key management
- Unit tests and linting with `pytest` and `ruff`

## Project Structure
```
sentient-portfolio-analyst/
├── app.py                  # Pathway pipeline and agent
├── dashboard.py            # Streamlit UI
├── portfolio.csv           # Simulated portfolio transactions
├── requirements.txt        # Dependencies
├── .env.example            # Environment variable template
├── tests/                  # Unit and integration tests
└── README.md               # Documentation
```

## Requirements
- Python `3.10+`

## Setup
- Create `.env` from `.env.example` and set keys:
```
ALPHA_VANTAGE_API_KEY="..."
TAVILY_API_KEY="..."
OPENAI_API_KEY="..."
TICKERS="AAPL,MSFT,NVDA,GOOGL,TSLA"
PRICE_POLL_INTERVAL_SEC="60"
NEWS_POLL_INTERVAL_SEC="300"
```
- Install dependencies:
```
pip install -r sentient-portfolio-analyst/requirements.txt
```

## Run
- Terminal 1: backend (Pathway pipeline)
```
cd sentient-portfolio-analyst
python app.py
```
- Terminal 2: dashboard (Streamlit UI)
```
cd sentient-portfolio-analyst
streamlit run dashboard.py

### Usage Examples
- Add or edit holdings in the dashboard; updates stream to `live_portfolio_output.jsonl`.
- Review agent explanations with sentiment and reasoning in `agent_explanations_output.jsonl`.
```

## API & Integration
This app uses file-based streaming sinks for robust decoupling:
- Portfolio stream: `live_portfolio_output.jsonl`
- Explanations stream: `agent_explanations_output.jsonl`

The dashboard reads these files continuously, enabling simple, secure communication without exposing a runtime HTTP surface.

## Testing
```
pytest -q sentient-portfolio-analyst/tests
```

## Deployment
- Local: as above
- Container: see `docs/DEPLOYMENT.md` and `Dockerfile`
- Keys: always supply via environment variables, never hard-coded.

## Contribution Guidelines
1. Fork the repository and create a feature branch.
2. Keep changes focused and add tests where appropriate.
3. Open a PR with a clear description and screenshots for UI changes.

## License
MIT License (recommendation). Add a `LICENSE` file if absent.

## Security & Best Practices
- Never commit secrets; use `.env` or env vars from your platform
- Handle rate limits and network errors gracefully (retries, logging)
- Limit domains for news sources; validate inputs
- Follow PEP 8; use `ruff` to lint and `black` (optional) to format

## Documentation
- System Architecture: `docs/SYSTEM_ARCHITECTURE.md`
- API Documentation: `docs/API.md`
- Deployment Guide: `docs/DEPLOYMENT.md`
- User Guide: `docs/USER_GUIDE.md`

## Notes
- If keys are missing, connectors idle but pipeline runs, allowing local UI testing.
- The dashboard gracefully handles empty streams and shows “waiting” messages.

## Troubleshooting
- Ensure keys are correct and not rate-limited
- Check `logs/app.log` for connector and agent activity
- Verify JSONL files are being written in the working directory
