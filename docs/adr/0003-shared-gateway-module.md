# 0003 - One shared gateway module for auth, rate limit, headers, metrics and readiness
**Status:** accepted (2026-12-29)

**Context.** Before 1.2.0 only BP7 had a rate limit, request ids, security headers and Prometheus metrics; the
other services had a single shared key and none of the rest.

**Decision.** `src/services/platform_security.py` (stdlib + FastAPI + prometheus_client) is installed by every
service with one call, `install_platform(app, service=..., ready=...)`; `service_auth.require_api_key` adds named,
rotatable keys and the per-client token bucket. BP7 keeps its older JSON `/metrics` and per-minute limiter for
compatibility; the shared exposition is at `/metrics/platform` there.

**Consequences.** One place to change a control, identical behaviour and metric names (`c360_*`) across services,
one alert rule set. Tests start every app and check the controls on all eight.
