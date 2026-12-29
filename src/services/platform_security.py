"""
src/services/platform_security.py - Customer360 Navigator

One shared production gateway for all eight FastAPI services (BP1-BP7 and the simulated Activation
Layer), so every container enforces the same controls without each service re-implementing them.
Pattern adapted from the FraudShield v1.2.0 scoring API.

What `install_platform(app, ...)` adds to a service (each choice is a real control, none decorative):

  - X-Request-ID on every response (a caller-supplied id is accepted only if it is short and safe).
  - Security headers on every response: nosniff, frame DENY, no-referrer, no-store, a JSON-only
    Content-Security-Policy (relaxed only for /docs and /redoc) and Cross-Origin-Resource-Policy.
  - Prometheus metrics in the default registry (`c360_*`), served OPEN at `/metrics` (or another
    path for BP7, whose `/metrics` is an older authenticated JSON route kept for compatibility).
    Metrics may carry client NAMES (never keys); logs carry no client identity at all.
  - `/ready`: 200 only when the service's model/artifact is loaded and verified, otherwise 503 with
    a short public reason, so Kubernetes never routes traffic to a pod that would answer 503.
  - One JSON log line per request (route, status, latency, request id) - never request bodies,
    feature values, API keys, client names or anything derived from the key configuration.

Authentication and rate limiting live in `service_auth.require_api_key` (named, rotatable keys from
C360_API_KEYS="client-a:key1,client-b:key2" plus the single C360_API_KEY as client "default",
constant-time comparison, per-client token bucket answering 429 + Retry-After).

Dependencies: stdlib, fastapi/starlette and prometheus_client only - installed in every service image.
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Optional

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, Counter, Gauge, Histogram, generate_latest

OPEN_PATHS = frozenset({"/", "/health", "/ready", "/metrics", "/metrics/platform", "/v1/health"})
_REQUEST_ID_OK = re.compile(r"^[A-Za-z0-9._-]{1,64}$")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Cross-Origin-Resource-Policy": "same-origin",
}
_DOCS_CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data: https://fastapi.tiangolo.com; "
    "frame-ancestors 'none'"
)


# --------------------------------------------------------------------------------------------- JSON logging
class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        entry.update(getattr(record, "fields", {}))
        return json.dumps(entry, default=str)


logger = logging.getLogger("c360.platform")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(_JsonFormatter())
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def log(level: int, message: str, **fields: Any) -> None:
    """One JSON object per line. Callers must never pass request bodies, keys or client names."""
    logger.log(level, message, extra={"fields": fields})


# --------------------------------------------------------------------------------------------- metrics
def _metric(cls, name: str, doc: str, labels: list[str], **kw):
    """Reuse a collector already registered (module re-imports in tests) instead of failing."""
    existing = REGISTRY._names_to_collectors.get(name)  # noqa: SLF001 - the public API has no lookup
    return existing if existing is not None else cls(name, doc, labels, **kw)


REQUESTS = _metric(
    Counter, "c360_requests_total", "Requests by service, route and status", ["service", "route", "status"]
)
LATENCY = _metric(
    Histogram,
    "c360_request_seconds",
    "Request latency in seconds",
    ["service", "route"],
    buckets=(0.002, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 10.0),
)
CLIENT_REQUESTS = _metric(
    Counter, "c360_client_requests_total", "Authenticated requests by client", ["service", "client"]
)
RATE_LIMITED = _metric(
    Counter, "c360_rate_limited_total", "Requests refused by the rate limit", ["service", "client"]
)
UNAUTHORISED = _metric(
    Counter, "c360_unauthorised_total", "Requests refused for a missing or wrong key", ["service"]
)
ARTIFACT_LOADED = _metric(
    Gauge, "c360_artifact_loaded", "1 when the verified model/artifact is loaded", ["service"]
)
INTEGRITY_FAILURES = _metric(
    Counter,
    "c360_model_integrity_failures_total",
    "Model files refused (SHA-256 fingerprint mismatch)",
    ["service"],
)
DECISIONS = _metric(
    Counter, "c360_decisions_total", "Served predictions/decisions by outcome", ["service", "outcome"]
)


def record_decision(service: str, outcome: str) -> None:
    """Domain counter (e.g. BP3 escalate / no-escalate) used by the drift alert rules."""
    DECISIONS.labels(service, str(outcome)).inc()


# --------------------------------------------------------------------------------------------- rate limit
class TokenBucket:
    """Per-client token bucket: `rate` requests/s sustained, `burst` peak. In memory, per process
    (one worker per container), so the limit also holds on Docker Compose, not only at the ingress."""

    def __init__(self, rate: float, burst: float) -> None:
        self.rate, self.burst = rate, burst
        self._state: dict[str, tuple[float, float]] = {}
        self._lock = threading.Lock()

    def take(self, client: str) -> float:
        """0 when allowed, otherwise the seconds to wait before retrying."""
        if self.rate <= 0:
            return 0.0
        now = time.monotonic()
        with self._lock:
            tokens, last = self._state.get(client, (self.burst, now))
            tokens = min(self.burst, tokens + (now - last) * self.rate)
            if tokens >= 1.0:
                self._state[client] = (tokens - 1.0, now)
                return 0.0
            self._state[client] = (tokens, now)
            return (1.0 - tokens) / self.rate


_LIMITERS: dict[tuple[float, float], TokenBucket] = {}
_LIMITERS_LOCK = threading.Lock()


def rate_limit_settings() -> tuple[float, float]:
    """Read live so a deployment (or a test) can change it without a code change. 0 disables."""
    try:
        rate = float(os.environ.get("C360_RATE_LIMIT_RPS", "50"))
    except ValueError:
        rate = 50.0
    try:
        burst = float(os.environ.get("C360_RATE_LIMIT_BURST", str(max(1.0, 2 * rate))))
    except ValueError:
        burst = max(1.0, 2 * rate)
    return rate, burst


def limiter() -> TokenBucket:
    key = rate_limit_settings()
    with _LIMITERS_LOCK:
        if key not in _LIMITERS:
            _LIMITERS[key] = TokenBucket(*key)
        return _LIMITERS[key]


def retry_after_seconds(wait: float) -> str:
    return str(max(1, math.ceil(wait)))


# --------------------------------------------------------------------------------------------- public reasons
def public_path(path: Any) -> str:
    """A path as it may appear in /health, /ready or an error body: relative to the project root
    (C360_PROJECT_ROOT) when inside it, otherwise just the file name - never an absolute path."""
    p = Path(str(path))
    root = os.environ.get("C360_PROJECT_ROOT")
    if root:
        try:
            return p.resolve().relative_to(Path(root).resolve()).as_posix()
        except (ValueError, OSError):
            pass
    for anchor in ("notebooks", "models", "governance", "configs"):
        if anchor in p.parts:
            return Path(*p.parts[p.parts.index(anchor) :]).as_posix()
    return p.name


# --------------------------------------------------------------------------------------------- install
ReadyCheck = Callable[[], tuple[bool, Optional[str]]]


def _finish(response: Response, request_id: str, path: str) -> Response:
    for key, value in SECURITY_HEADERS.items():
        response.headers.setdefault(key, value)
    if path in ("/docs", "/redoc", "/v1/docs"):
        response.headers["Content-Security-Policy"] = _DOCS_CSP
    response.headers["X-Request-ID"] = request_id
    return response


def install_platform(
    app: FastAPI, *, service: str, ready: ReadyCheck, metrics_path: str = "/metrics"
) -> None:
    """Adds the gateway middleware plus open `/ready` and Prometheus routes to `app`."""
    app.state.c360_service = service

    @app.middleware("http")
    async def _platform_gateway(request: Request, call_next):  # noqa: ANN202 - Starlette signature
        start = time.perf_counter()
        path = request.url.path
        incoming = request.headers.get("X-Request-ID", "")
        request_id = incoming if _REQUEST_ID_OK.match(incoming) else uuid.uuid4().hex
        request.state.request_id = request_id
        request.state.c360_service = service
        response = await call_next(request)
        route = getattr(request.scope.get("route"), "path", "unmatched")
        elapsed = time.perf_counter() - start
        REQUESTS.labels(service, route, str(response.status_code)).inc()
        LATENCY.labels(service, route).observe(elapsed)
        if path not in OPEN_PATHS:
            log(
                logging.INFO,
                "request",
                service=service,
                request_id=request_id,
                route=route,
                status=response.status_code,
                ms=round(elapsed * 1000, 3),
            )
        return _finish(response, request_id, path)

    @app.get("/ready", tags=["meta"])
    def ready_route() -> JSONResponse:
        """Readiness: 200 only with a loaded, verified model/artifact; 503 with a public reason otherwise."""
        ok, reason = ready()
        ARTIFACT_LOADED.labels(service).set(1 if ok else 0)
        if not ok:
            return JSONResponse({"ready": False, "service": service, "reason": reason}, status_code=503)
        return JSONResponse({"ready": True, "service": service})

    @app.get(metrics_path, include_in_schema=False)
    def prometheus_metrics() -> Response:
        ok, _ = ready()
        ARTIFACT_LOADED.labels(service).set(1 if ok else 0)
        return Response(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)
