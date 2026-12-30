# Security policy

## Supported versions
| Version | Supported |
|---|---|
| 1.3.x (main) | ✅ security fixes |
| 1.2.x | ✅ security fixes until 1.4 |
| < 1.2 | ❌ upgrade to 1.3 |

## Reporting a vulnerability
Please **do not open a public issue**. Use GitHub's private reporting: **Security → Report a vulnerability** on this
repository. You will get an acknowledgement within 5 working days and a fix or a documented decision within 30 days.

## What protects this platform (v1.2.0)
| Layer | Control |
|---|---|
| Code | CodeQL (`codeql.yml`) on every push and pull request; black/isort/flake8/ruff; blocking mypy on the shared serving platform; bandit; pre-commit with gitleaks |
| Dependencies | pip-audit on every requirements file, weekly; grouped monthly Dependabot for pip, GitHub Actions and the 8 base images (majors ignored); dependency review on pull requests |
| Attack testing | OWASP ZAP active scan of all 8 running service containers on every pull request; High findings fail the build |
| Repository | Trivy scan for vulnerabilities, secrets and misconfiguration; gitleaks over the full history; OpenSSF Scorecard; third-party actions pinned by commit |
| Model files | every joblib bundle is SHA-256 checked (metadata `joblib_sha256`, `<bundle>.sha256` sidecar or `C360_MODEL_SHA256`) **before** it is unpickled; a mismatch or a missing fingerprint is refused, `/ready` answers 503 and the `C360ModelIntegrityFailure` alert fires |
| Container | base image pinned by digest; non-root uid/gid 10001; read-only root filesystem (tmpfs for `/tmp` and `/app/governance`); all Linux capabilities dropped; seccomp RuntimeDefault; one Uvicorn worker per container |
| Supply chain | every release image signed keylessly with Sigstore cosign and the signature verified in the same run; SLSA build provenance attested; SBOM attached; Kubernetes bundles pinned to the digests; Kyverno admits only images signed by this repository's release workflow |
| Runtime | named, rotatable `X-API-Key` keys (`C360_API_KEYS="client-a:key1,client-b:key2"` plus `C360_API_KEY` as client `default`; Vault via `C360_SECRETS_PROVIDER=vault`), constant-time comparison over every key; per-client token-bucket rate limit (`C360_RATE_LIMIT_RPS`, default 50/s, 429 + `Retry-After`) plus 100 requests/s at the ingress; batch limits; security headers incl. Content-Security-Policy and Cross-Origin-Resource-Policy; `X-Request-ID`; TLS at the ingress; default-deny NetworkPolicy |
| Data and logs | raw data never committed; JSON logs carry request id, route, status and latency - never request bodies, feature values, keys or client names (per-client counts exist only in Prometheus metrics); public error reasons never contain absolute paths or exception text; BP6 screens narratives for PII before any GenAI call |

Open routes (no key): `/`, `/health`, `/ready`, `/metrics` (BP7: `/metrics/platform`). Incident handling for each
alert, key rotation and rollback: [docs/RUNBOOK.md](docs/RUNBOOK.md).

## Accepted advisories
Advisories with **no fixed release** that were assessed and accepted. Each is ignored by name only (`.trivyignore`,
`pip-audit --ignore-vuln`) and re-checked whenever Dependabot proposes an upgrade.

| Advisory | Package | Why it does not apply here | Reviewed |
|---|---|---|---|
| CVE-2026-92786 | lightgbm | Needs a crafted model file. LightGBM is only a screened benchmark candidate in the gate notebooks; it is in no service image and never loads an outside model file. | 2026-12-29 |
| CVE-2026-137940 | pillow (indirect, via matplotlib / python-pptx) | Needs `ImageMath` on a crafted image. No service reads images; the report notebooks only write charts they drew themselves. | 2026-12-29 |

Fixed in 1.2.0: black 24.10.0 (PYSEC-2026-2120, PYSEC-2026-2121, CVE-2026-114134) upgraded to 26.10.1.

---

## Historical record (written 2026-09-26 to 2026-11-02, kept unedited for provenance)
The sections below describe the controls as they were added before v1.2.0. Where they differ from the table above
(for example "only BP7 has a rate limiter", "one shared secret", "`/` and `/health` are the only open routes"),
the table above is current.


## Static analysis
`bandit` runs in CI on every push across `src/` and `tests/`. Current real result: **0 findings**
(two narrow, documented conventions are explicitly skipped: `B101` assert-statements in test files, and
`B404`/`B603` subprocess usage in the deployment-readiness verdict modules, which is its whole job —
each suppression is an inline `# nosec` on the exact flagged line, never a blanket ignore).

## Secrets
No API key, token, or credential is ever committed. Real secrets this project uses (a Google Gemini
API key for BP6, and the shared API key described below) are read from environment variables at
runtime only. `.gitignore` excludes `.env`, `*.pem`, and `*.key` project-wide.

## Authentication (added 2026-09-26)
All 7 FastAPI services (`src/services/*.py`) require an `X-API-Key` header matching the
`C360_API_KEY` environment variable, enforced by a shared dependency
(`src/services/service_auth.py::require_api_key`) on every route except `GET /` and `GET /health`
(left open for container orchestrators, load balancers, and uptime monitors to probe with no
secret). Design, fail-closed on both sides:

- A service with `C360_API_KEY` unset in its environment refuses every protected request with
  `503` naming exactly what to set - it never silently falls back to accepting unauthenticated
  requests, matching this project's zero-fabrication/no-silent-failure convention.
- A request with a missing or wrong key gets `401`. Comparison uses `hmac.compare_digest`, not
  `==`, so a wrong key is rejected in constant time.
- One shared secret across all 7 services (not one per service) - this project ships one
  deployment unit (`docker-compose.yml` aggregates all 7), matching the precedent BP6's own
  single shared `GEMINI_API_KEY` already set.

Set `C360_API_KEY` in `.env` (see `.env.example`) or your shell before starting any service -
`docker-compose.yml` and each per-service `docker-compose.yml` under `src/services/docker/`
require it (`${C360_API_KEY:?...}`) and refuse to start a container without it.

## Rate limiting (added 2026-09-26)
BP7's FastAPI service (`src/services/bp7_decision_engine_service.py`) adds an in-memory,
per-process rate limiter as part of its "deploy as a real public API" hardening pass - fixed
window, keyed by the caller's `X-API-Key` (falling back to client IP), `C360_RATE_LIMIT_PER_MINUTE`
requests per minute (default 120, `0` disables it). `GET /` and `GET /health` are exempt, matching
the authentication exemption above (orchestrator/uptime probes need no secret and no rate limit).
An over-limit request gets `429` with a `Retry-After` header and the same consistent JSON error
envelope every other error uses (see below).

Explicitly disclosed, not glossed over: this limiter is real but in-memory and per-process - it
resets on every restart and is not shared across instances. That is an honest fit for the
single-instance Render free-tier deployment this hardening pass targets (see
`RENDER_DEPLOYMENT.md`), not a claim of a production-grade distributed rate limiter. The other 6
services do not yet have this - only BP7 was in scope for this deployment-hardening pass.

## Structured error responses (added 2026-09-26)
Every 4xx/5xx BP7 returns (bare or under `/v1`) carries a consistent JSON envelope -
`error_code`, `status_code`, and a `request_id` (also echoed as the `X-Request-ID` response
header, generated per-request or propagated from a caller-supplied `X-Request-ID` header) - in
addition to the existing `detail` field every pre-hardening caller already relies on. This never
changes an HTTP status code, only adds machine-readable structure and a value to correlate a
client-reported error against server-side logs.

## Observability (added 2026-09-26)
BP7's `GET /metrics/prometheus` (real Prometheus exposition-format metrics - see `MONITORING.md`)
requires the same `X-API-Key` header as every other governance endpoint (`/model-info`, `/metrics`)
and is subject to the same in-memory rate limiter described above - it is never left open the way
some real-world Prometheus setups leave their metrics port. Because Prometheus's native
`authorization:` scrape-config block only supports `Authorization: Bearer` tokens, never an
arbitrary header name, `MONITORING.md` documents using Prometheus's `http_headers` scrape-config
field (2.47+) to send `X-API-Key` on each scrape. The optional periodic background self-test
refresh (`C360_SELF_TEST_METRICS_INTERVAL_SECONDS`) runs entirely in-process and makes no network
call of any kind - it re-reads the same real, local Gate 5 CSV `GET /decide/self-test` already
reads.

## Secrets management (added 2026-09-26)
Today every secret above is a plain environment variable - a normal, honest way to run a solo
local/demo deployment, but not how a real production system should manage secrets long-term. See
`SECRETS_MANAGEMENT.md` for a real, CI-verified proof-of-concept (`docs/secrets_management_demo/`
+ `.github/workflows/vault-verify.yml`) of a HashiCorp Vault dev-mode alternative, and what real
production Vault would still need beyond it.

## Dependencies
`requirements.txt` and `pyproject.toml` pin minimum versions for every real direct import found in `src/`
(derived by grepping actual imports, not copied wholesale from an unrelated template).

## Reporting a vulnerability
This is an independent portfolio project, not a maintained production service. If you find a real issue,
open a GitHub issue on this repository describing it — there is no dedicated security contact or bug
bounty program.
