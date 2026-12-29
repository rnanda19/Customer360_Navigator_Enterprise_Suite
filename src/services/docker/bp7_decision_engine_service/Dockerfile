# Customer360 Navigator - BP7 Customer Navigator Decision Engine service image (v1.2.0 platform standard).
#
# Build from the REPOSITORY ROOT (this file's .dockerignore sits next to it):
#   docker build -f src/services/docker/bp7_decision_engine_service/Dockerfile -t c360-bp7-decision-engine-service .
#
# Security choices (real, not decorative):
#   - slim base image pinned by digest (Dependabot proposes new digests; minor/major Python bumps are ignored)
#   - non-root uid/gid 10001 (matches the Kubernetes securityContext); runs with a read-only root filesystem
#     (writable /tmp and /app/governance are tmpfs/emptyDir mounts in compose and Kubernetes)
#   - model bundles are SHA-256 verified before they are unpickled; /ready answers 503 until the real
#     artifact is loaded and verified (src/services/platform_security.py)
#   - one Uvicorn worker per container: scale out with replicas, which also keeps the Prometheus counters exact
#   - API keys (C360_API_KEY and/or named C360_API_KEYS) and GEMINI_API_KEY are run-time secrets, never baked in
# The Gate 5 CSV is a Git LFS object (542,882,377 bytes): build from a checkout with `git lfs pull` done.
# PORT may be overridden (Render); the startup row index keeps point lookups off the full-file scan.

FROM python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d

LABEL org.opencontainers.image.title="Customer360 Navigator - BP7 Customer Navigator Decision Engine"
LABEL org.opencontainers.image.description="Read-only lookup over BP7's real full-population Gate 5 decision records (1,048,575 rows) - never a live model call."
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
        "polars>=1.9" \
        "pandas>=2.2" \
        "numpy>=1.26" \
        "scipy>=1.13" \
        "scikit-learn>=1.5" \
        "joblib>=1.3" \
        "PyYAML>=6.0"

COPY --chown=10001:10001 PROJECT_STRUCTURE_LOCKED.md ./PROJECT_STRUCTURE_LOCKED.md
COPY --chown=10001:10001 src/ ./src/
COPY --chown=10001:10001 notebooks/bp7_customer_navigator_decision_engine/artifacts/gate5_full_population_decision_records.csv ./notebooks/bp7_customer_navigator_decision_engine/artifacts/gate5_full_population_decision_records.csv
COPY --chown=10001:10001 notebooks/bp7_customer_navigator_decision_engine/artifacts/gate5_decision_layer_summary.json ./notebooks/bp7_customer_navigator_decision_engine/artifacts/gate5_decision_layer_summary.json

RUN mkdir -p /app/governance && chown 10001:10001 /app/governance

USER 10001:10001

EXPOSE 8007

HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD python -c "import os,urllib.request,sys; p=os.environ.get('PORT','8007'); sys.exit(0 if urllib.request.urlopen(f'http://127.0.0.1:{p}/health', timeout=3).status == 200 else 1)"

CMD ["sh", "-c", "exec uvicorn services.bp7_decision_engine_service:app --host 0.0.0.0 --port ${PORT:-8007} --workers 1"]
