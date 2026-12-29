"""
src/services/service_auth.py — Customer360 Navigator

Shared API-key authentication dependency for all 7 FastAPI services (BP1-BP7). Deliberately its
own module, NOT part of service_common.py: service_common.py transitively imports
models/model_persistence.py (joblib/numpy/pandas/scipy), which BP4/BP5/BP6/BP7's own Dockerfiles
never install (grep-verified against each service's own real imports - see each Dockerfile's
"MINIMAL REAL RUNTIME DEPENDENCY LIST" comment). Importing service_common from those 4 services
would silently break their containers at startup the first time this dependency is exercised, with
a ModuleNotFoundError for a package that Dockerfile never installs. This module imports only
stdlib (hmac) and fastapi, plus the sibling `secrets_provider` module (Phase J - itself stdlib +
fastapi only, see its own docstring) - all already installed/shipped in every one of the 7
services' Dockerfiles (every one already does `COPY src/ ./src/`) - it is safe for all 7 services
to import with zero new runtime dependencies.

Design, matching this project's zero-fabrication/no-silent-failure convention already established
in service_common.py's ModelBundleHandle (a missing model bundle is a documented 503, never a
fabricated prediction): a service with no C360_API_KEY set in its environment is a misconfigured
service, not an open one. It serves 503 on every protected endpoint, naming exactly what to set,
rather than silently accepting an unauthenticated request. A request presenting a missing or wrong
key gets 401. `/` and `/health` stay unauthenticated on every service (container orchestrators,
load balancers, and uptime monitors need to probe those with no secret).

Keys: C360_API_KEY (one shared secret, client name "default") and/or named, rotatable keys in
C360_API_KEYS ("client-a:key1,client-b:key2"). Rotation: add the new named key, redeploy, move the
client over, remove the old key, redeploy. See SECURITY.md and .env.example.

v1.2.0 platform pass: also applies the per-client token-bucket rate limit (429 + Retry-After) and
records per-client Prometheus counters (services.platform_security). Imports stay stdlib + fastapi +
prometheus_client, which every service image installs.
"""

from __future__ import annotations

import hmac
import os
from typing import Optional

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyHeader

from services import platform_security
from services.secrets_provider import (
    SecretNotFoundError,
    SecretsProviderUnavailableError,
    get_secrets_provider,
)

API_KEY_ENV_VAR = "C360_API_KEY"
NAMED_API_KEYS_ENV_VAR = "C360_API_KEYS"
API_KEY_HEADER_NAME = "X-API-Key"

_api_key_header = APIKeyHeader(name=API_KEY_HEADER_NAME, auto_error=False)


def _named_keys() -> dict[str, str]:
    """Named, rotatable keys from C360_API_KEYS='analyst-ui:key1,batch-job:key2' (read live, so a
    rotation is a redeploy with the new key added, then another with the old one removed)."""
    keys: dict[str, str] = {}
    for part in os.environ.get(NAMED_API_KEYS_ENV_VAR, "").split(","):
        name, sep, key = part.strip().partition(":")
        if sep and name and key:
            keys[name] = key
    return keys


def configured_keys() -> dict[str, str]:
    """Every accepted key by client name. C360_API_KEY (resolved through the configured secrets
    provider - env by default, Vault on opt-in) is the client "default". Raises the provider's own
    errors only when NO key at all can be resolved, so a Vault outage with named keys still works."""
    keys = _named_keys()
    try:
        single = get_secrets_provider().get_secret(API_KEY_ENV_VAR)
    except (SecretNotFoundError, SecretsProviderUnavailableError):
        if keys:
            return keys
        raise
    if single:
        keys.setdefault("default", single)
    return keys


def _client_for(supplied: str, keys: dict[str, str]) -> Optional[str]:
    """Constant-time check against every key, with no early exit, so timing does not reveal which
    key nearly matched or how many keys exist."""
    match = None
    for name, key in keys.items():
        if hmac.compare_digest(supplied.encode(), key.encode()):
            match = name
    return match


def require_api_key(request: Request, provided_key: Optional[str] = Security(_api_key_header)) -> None:
    """FastAPI dependency - attach with `dependencies=[Depends(require_api_key)]` on every route
    except `/`, `/health`, `/ready` and `/metrics`. Raises before the route body ever runs, so an
    unauthenticated, misconfigured or rate-limited request never reaches model inference, a GenAI
    call, or a read of any real artifact.

    Fails closed on every path: a service whose secrets backend cannot resolve any key refuses every
    protected request with 503 rather than silently serving it unauthenticated; a missing or wrong
    key is 401; a client over its per-client token bucket (C360_RATE_LIMIT_RPS, default 50/s, burst
    2x; 0 disables) is 429 with Retry-After. The 503 detail never includes a secret value, and no
    response or log line names the client - per-client counts live only in the Prometheus metrics.
    """
    service = getattr(request.state, "c360_service", None) or getattr(
        request.app.state, "c360_service", "c360"
    )
    try:
        keys = configured_keys()
    except SecretsProviderUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail=(
                f"Service misconfigured: the configured secrets provider could not be reached "
                f"to resolve {API_KEY_ENV_VAR}. Refusing to serve an unauthenticated request "
                f"rather than silently allowing one. Detail: {exc}"
            ),
        ) from exc
    except SecretNotFoundError:
        raise HTTPException(
            status_code=503,
            detail=(
                f"Service misconfigured: {API_KEY_ENV_VAR} is not set. Set it to a real secret "
                "before starting this service - see SECURITY.md and .env.example. Refusing to "
                "serve an unauthenticated request rather than silently allowing one."
            ),
        )
    client = _client_for(provided_key or "", keys) if provided_key else None
    if client is None:
        platform_security.UNAUTHORISED.labels(service).inc()
        raise HTTPException(
            status_code=401,
            detail=f"Missing or invalid {API_KEY_HEADER_NAME} header.",
        )
    wait = platform_security.limiter().take(f"{service}:{client}")
    if wait > 0:
        platform_security.RATE_LIMITED.labels(service, client).inc()
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded.",
            headers={"Retry-After": platform_security.retry_after_seconds(wait)},
        )
    platform_security.CLIENT_REQUESTS.labels(service, client).inc()
    request.state.client = client
    return None
