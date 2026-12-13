# Backend image: FastAPI + trained model artifacts. Build from the repository root.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PULSEIQ_DATA_PATH=/app/data/wdbc.csv \
    PULSEIQ_ARTIFACT_DIR=/app/artifacts \
    PULSEIQ_DB_PATH=/app/var/pulseiq.db

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY data/wdbc.csv ./data/wdbc.csv
COPY artifacts ./artifacts

RUN useradd --create-home --uid 10001 app \
 && mkdir -p /app/var && chown -R app:app /app/var
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=2).status == 200 else 1)"

# Two workers: each loads its own copy of the model (about 10 MB in memory).
CMD ["uvicorn", "pulseiq.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--proxy-headers"]
