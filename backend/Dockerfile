# ---- Stage 1: train the model from the scraped CSVs --------------------------
FROM python:3.13-slim AS train
ENV PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1
WORKDIR /src
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
# Walk-forward backtest + final model (~10 s). Then drop the 15 MB of raw CSVs so
# they never reach the runtime image.
RUN python -m ml.train && rm -rf app/scraper/stock_reports

# ---- Stage 2: slim API image serving precomputed predictions -----------------
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY --from=train /src/app ./app
COPY --from=train /src/ml ./ml
COPY --from=train /src/artifacts ./artifacts
RUN useradd --create-home appuser
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
