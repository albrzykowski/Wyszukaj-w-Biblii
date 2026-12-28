# Search/load container (SPEC-SEARCH; decisions in DECISIONS.md ADR-15).
# Models are NOT baked in: they download on first use into mounted cache
# volumes (image stays ~1 GB instead of ~7 GB).
# Build speed (BUG-9 era lesson): dependency layers come FIRST and change
# only when pyproject.toml changes; pip cache persists via a BuildKit cache
# mount, so code-only rebuilds skip all downloads (seconds, not minutes).
# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    HF_HUB_DISABLE_SHARED_BLOBS=1 \
    FASTEMBED_CACHE_PATH=/var/cache/fastembed \
    HF_HOME=/var/cache/huggingface \
    HOST=0.0.0.0 \
    PORT=8000

WORKDIR /app

# 1) Dependencies first: this layer is cached unless pyproject.toml changes.
COPY pyproject.toml README.md ./
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install . \
    && python -m spacy download pl_core_news_lg \
    && mkdir -p /var/cache/fastembed /var/cache/huggingface

# 2) Our code: reinstalled fast (--no-deps, all deps already present).
COPY app/ app/
COPY config/ config/
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-deps --no-cache-dir .

# Entry point: `python -m <CMD>`; the load service overrides CMD with
# "app.load --source-file=..." (see docker-compose.yml).
ENTRYPOINT ["python", "-m"]
CMD ["app.search"]
