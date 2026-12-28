# Search/load container (SPEC-SEARCH; decisions in DECISIONS.md ADR-15).
# Models are NOT baked in: BGE-M3 and the reranker download on first use
# into mounted cache volumes (image stays ~1 GB instead of ~7 GB).
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HUB_DISABLE_SHARED_BLOBS=1 \
    FASTEMBED_CACHE_PATH=/var/cache/fastembed \
    HF_HOME=/var/cache/huggingface \
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app

COPY pyproject.toml README.md ./
COPY app/ app/
COPY config/ config/

RUN pip install --no-cache-dir . \
    && python -m spacy download pl_core_news_lg \
    && mkdir -p /var/cache/fastembed /var/cache/huggingface

# Entry point: `python -m <CMD>`; the load service overrides CMD with
# "app.load --source-file=..." (see docker-compose.yml).
ENTRYPOINT ["python", "-m"]
CMD ["app.search"]
