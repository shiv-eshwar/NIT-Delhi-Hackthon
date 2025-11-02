FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    useradd -m appuser && \
    mkdir -p /app/logs && chown -R appuser:appuser /app

COPY . .
USER appuser

EXPOSE 8501

# Start backend and Streamlit via simple shell; for production use a process manager
CMD ["/bin/sh", "-c", "python app.py & streamlit run dashboard.py --server.headless true --server.port 8501"]