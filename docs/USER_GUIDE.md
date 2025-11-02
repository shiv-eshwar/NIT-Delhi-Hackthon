# User Guide

## Purpose
A real-time AI copilot for portfolio analysis that ingests prices and news, reasons over live context, and presents insights.

## Quick Start
1. Create `.env` from `.env.example` and add your keys.
2. Install dependencies: `python3 -m pip install -r requirements.txt`.
3. Run backend: `python app.py`.
4. Run UI: `streamlit run dashboard.py`.

## UI Overview
- Tabs:
  - `Portfolio`: Live holdings with price, market value, and change percent.
  - `AI Insights`: Short, grounded explanations per ticker.
  - `Analytics`: Summary metrics and charts.
- Sidebar Controls:
  - `Refresh rate`: Adjust UI polling interval.
  - `Visible tickers`: Filter displayed tickers.
  - `Show charts`: Toggle analytics charts.
  - `Theme`: Display-only selection.

## Troubleshooting
- If no data appears, verify JSONL files exist in the working directory.
- If connectors idle, confirm API keys are correctly set.
- Check `logs/app.log` for pipeline activity and errors.

## Security
- Keys are only loaded from environment; no secrets in repository.
- Logs avoid printing secrets; failures are captured with clear messages.