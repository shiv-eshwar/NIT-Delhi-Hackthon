# Deployment Guide

This guide covers local and containerized deployment for the Sentient Portfolio Analyst.

## Prerequisites
- Python 3.10+
- API keys stored in environment variables or `.env`

## Local
```
python3 -m pip install -r requirements.txt
cp .env.example .env  # then edit with your keys
python app.py  # terminal 1
streamlit run dashboard.py  # terminal 2
```

## Container
1. Build image:
```
docker build -t sentient-portfolio-analyst:latest .
```
2. Run container with keys:
```
docker run -p 8501:8501 -e ALPHA_VANTAGE_API_KEY=... -e TAVILY_API_KEY=... -e OPENAI_API_KEY=... sentient-portfolio-analyst:latest
```
3. Access UI at `http://localhost:8501`.

## Notes
- For production, use a process manager (e.g., `supervisord`) to run both backend and UI.
- Consider mounting a volume for JSONL outputs to share data with the UI.
- Keys should be injected via secrets manager or environment, never in code.