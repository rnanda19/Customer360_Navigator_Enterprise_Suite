# 0001 - One container per business problem, one worker per container
**Status:** accepted (2026-12-29)

**Context.** The eight services have very different dependencies and footprints: BP1-BP3 need scikit-learn and
XGBoost, BP6 the Gemini SDK, BP7 a 542,882,377-byte decision file, the Activation Layer almost nothing.

**Decision.** Each service is its own image and Kubernetes Deployment with one Uvicorn worker; scale with replicas
(HPA). The root docker compose file runs all eight with monitoring for local work.

**Consequences.** A dependency or CVE in one problem never ships in another image; Prometheus counters are exact per
process; the release builds, signs and scans eight images. In-memory rate limits are per pod (the ingress adds a
global limit).
