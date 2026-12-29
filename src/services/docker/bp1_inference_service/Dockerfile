# Customer360 Navigator - BP1 Customer Intent Classification service image (v1.2.0 platform standard).
#
# Build from the REPOSITORY ROOT (this file's .dockerignore sits next to it):
#   docker build -f src/services/docker/bp1_inference_service/Dockerfile -t c360-bp1-inference-service .
#
# Security choices (real, not decorative):
#   - slim base image pinned by digest (Dependabot proposes new digests; minor/major Python bumps are ignored)
#   - non-root uid/gid 10001 (matches the Kubernetes securityContext); runs with a read-only root filesystem
#     (writable /tmp and /app/governance are tmpfs/emptyDir mounts in compose and Kubernetes)
#   - model bundles are SHA-256 verified before they are unpickled; /ready answers 503 until the real
#     artifact is loaded and verified (src/services/platform_security.py)
#   - one Uvicorn worker per container: scale out with replicas, which also keeps the Prometheus counters exact
#   - API keys (C360_API_KEY and/or named C360_API_KEYS) and GEMINI_API_KEY are run-time secrets, never baked in
# The real champion bundle (bp1_champion_pipeline.joblib + bp1_model_metadata.json with its joblib_sha256) is
# gitignored: it exists only where the persistence notebook ran. Without it the service starts and /ready says 503.

FROM python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d

LABEL org.opencontainers.image.title="Customer360 Navigator - BP1 Customer Intent Classification"
LABEL org.opencontainers.image.description="Predicts a BANKING77 customer-intent class from raw complaint text."
LABEL org.opencontainers.image.source="https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite"

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    C360_PROJECT_ROOT=/app PYTHONPATH=/app/src

WORKDIR /app

RUN groupadd --gid 10001 c360service \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin c360service

RUN pip install --no-cache-dir \
        "fastapi>=0.115" \
        "pydantic>=2.0" \
        "uvicorn>=0.30" \
        "prometheus-client>=0.20" \
        "joblib>=1.3" \
        "numpy>=1.26" \
        "pandas>=2.2" \
        "scikit-learn>=1.5" \
        "scipy>=1.13"

COPY --chown=10001:10001 PROJECT_STRUCTURE_LOCKED.md ./PROJECT_STRUCTURE_LOCKED.md
COPY --chown=10001:10001 src/ ./src/
COPY --chown=10001:10001 models/bp1_customer_intent_classification/ ./models/bp1_customer_intent_classification/

RUN mkdir -p /app/governance && chown 10001:10001 /app/governance

USER 10001:10001

EXPOSE 8001

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=3).status == 200 else 1)"

CMD ["uvicorn", "services.bp1_inference_service:app", "--host", "0.0.0.0", "--port", "8001", "--workers", "1"]
