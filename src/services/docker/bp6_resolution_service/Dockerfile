# Customer360 Navigator - BP6 GenAI Resolution Assistant service image (v1.2.0 platform standard).
#
# Build from the REPOSITORY ROOT (this file's .dockerignore sits next to it):
#   docker build -f src/services/docker/bp6_resolution_service/Dockerfile -t c360-bp6-resolution-service .
#
# Security choices (real, not decorative):
#   - slim base image pinned by digest (Dependabot proposes new digests; minor/major Python bumps are ignored)
#   - non-root uid/gid 10001 (matches the Kubernetes securityContext); runs with a read-only root filesystem
#     (writable /tmp and /app/governance are tmpfs/emptyDir mounts in compose and Kubernetes)
#   - model bundles are SHA-256 verified before they are unpickled; /ready answers 503 until the real
#     artifact is loaded and verified (src/services/platform_security.py)
#   - one Uvicorn worker per container: scale out with replicas, which also keeps the Prometheus counters exact
#   - API keys (C360_API_KEY and/or named C360_API_KEYS) and GEMINI_API_KEY are run-time secrets, never baked in
# Serves real committed BP1-BP6 artifacts; GEMINI_API_KEY is a run-time secret, never baked in.

FROM python:3.11-slim@sha256:460ebf263e489b10d56154d7e3f4380623a3dbbb28c1c71d49a0a9766864801d

LABEL org.opencontainers.image.title="Customer360 Navigator - BP6 GenAI Resolution Assistant"
LABEL org.opencontainers.image.description="Grounded-generation resolution recommendations (Google Gemini), every one routed to PENDING_HUMAN_REVIEW."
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
        "pandas>=2.0" \
        "google-genai>=1.0"

COPY --chown=10001:10001 PROJECT_STRUCTURE_LOCKED.md ./PROJECT_STRUCTURE_LOCKED.md
COPY --chown=10001:10001 src/ ./src/
COPY --chown=10001:10001 notebooks/bp1_customer_intent_classification/artifacts/executive_rollup_manifest.json ./notebooks/bp1_customer_intent_classification/artifacts/executive_rollup_manifest.json
COPY --chown=10001:10001 notebooks/bp2_customer_friction_classification/artifacts/executive_rollup_manifest.json ./notebooks/bp2_customer_friction_classification/artifacts/executive_rollup_manifest.json
COPY --chown=10001:10001 notebooks/bp3_complaint_escalation_prediction/artifacts/executive_rollup_manifest.json ./notebooks/bp3_complaint_escalation_prediction/artifacts/executive_rollup_manifest.json
COPY --chown=10001:10001 notebooks/bp4_customer_journey_analytics/artifacts/executive_rollup_manifest.json ./notebooks/bp4_customer_journey_analytics/artifacts/executive_rollup_manifest.json
COPY --chown=10001:10001 notebooks/bp5_root_cause_driver_analytics/artifacts/executive_rollup_manifest.json ./notebooks/bp5_root_cause_driver_analytics/artifacts/executive_rollup_manifest.json
COPY --chown=10001:10001 notebooks/bp6_genai_resolution_assistant/artifacts/gate2_pii_screened_narrative_text.csv ./notebooks/bp6_genai_resolution_assistant/artifacts/gate2_pii_screened_narrative_text.csv
COPY --chown=10001:10001 notebooks/bp6_genai_resolution_assistant/artifacts/gate4_explainability_trace.json ./notebooks/bp6_genai_resolution_assistant/artifacts/gate4_explainability_trace.json

RUN mkdir -p /app/governance && chown 10001:10001 /app/governance

USER 10001:10001

EXPOSE 8006

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8006/health', timeout=3).status == 200 else 1)"

CMD ["uvicorn", "services.bp6_resolution_service:app", "--host", "0.0.0.0", "--port", "8006", "--workers", "1"]
