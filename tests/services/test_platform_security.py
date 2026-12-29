"""
tests/services/test_platform_security.py - Customer360 Navigator (v1.2.0 platform pass)

The shared production controls every one of the 8 services gets from
src/services/platform_security.py and src/services/service_auth.py: security headers, request ids,
/ready (503 until the real artifact is loaded and verified), open Prometheus metrics, named and
rotatable API keys, the per-client rate limit (429 + Retry-After), model-file integrity, and logs
that never carry keys or client names. Every service here runs against an EMPTY project root
(no artifacts), plus BP1 against a synthetic - clearly labelled - fitted bundle for the loaded path.
"""

from __future__ import annotations

import functools
import importlib
import io
import json
import logging

import pytest
from fastapi.testclient import TestClient
from tests.services.test_bp1_inference_service import _build_synthetic_bp1_bundle_file

TEST_API_KEY = "test-api-key-for-ci"

SERVICES = {
    "bp1": "services.bp1_inference_service",
    "bp2": "services.bp2_inference_service",
    "bp3": "services.bp3_inference_service",
    "bp4": "services.bp4_decision_service",
    "bp5": "services.bp5_driver_service",
    "bp6": "services.bp6_resolution_service",
    "bp7": "services.bp7_decision_engine_service",
    "activation": "services.bp_activation_service",
}
METRICS_PATH = {"bp7": "/metrics/platform"}


def _fresh(module_path: str):
    if module_path in importlib.sys.modules:
        del importlib.sys.modules[module_path]
    return importlib.import_module(module_path)


@pytest.fixture()
def empty_root(tmp_path, monkeypatch):
    (tmp_path / "PROJECT_STRUCTURE_LOCKED.md").write_text("marker\n", encoding="utf-8")
    monkeypatch.setenv("C360_PROJECT_ROOT", str(tmp_path))
    monkeypatch.setenv("C360_SELF_TEST_METRICS_INTERVAL_SECONDS", "0")
    return tmp_path


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_every_service_sends_security_headers_and_a_request_id(name, empty_root):
    module = _fresh(SERVICES[name])
    with TestClient(module.app) as client:
        r = client.get("/health", headers={"X-Request-ID": "trace-123"})
        assert r.status_code == 200
        assert r.headers["X-Request-ID"] == "trace-123"
        for header in (
            "X-Content-Type-Options",
            "X-Frame-Options",
            "Referrer-Policy",
            "Cache-Control",
            "Content-Security-Policy",
            "Cross-Origin-Resource-Policy",
        ):
            assert header in r.headers, header
        # an unsafe caller-supplied id is replaced, never echoed
        assert (
            client.get("/health", headers={"X-Request-ID": "bad id\r\nx"}).headers["X-Request-ID"] != "bad id"
        )


@pytest.mark.parametrize("name", sorted(n for n in SERVICES if n != "activation"))
def test_ready_is_503_with_a_public_reason_when_the_artifact_is_missing(name, empty_root):
    module = _fresh(SERVICES[name])
    with TestClient(module.app) as client:
        r = client.get("/ready")
        assert r.status_code == 503
        body = r.json()
        assert body["ready"] is False and body["reason"]
        assert str(empty_root) not in json.dumps(body), "no absolute paths in public reasons"
        assert str(empty_root) not in client.get("/health").text


def test_activation_layer_is_ready_without_artifacts(empty_root):
    module = _fresh(SERVICES["activation"])
    with TestClient(module.app) as client:
        assert client.get("/ready").json() == {"ready": True, "service": "activation"}


@pytest.mark.parametrize("name", sorted(SERVICES))
def test_prometheus_metrics_are_open_and_carry_platform_series(name, empty_root):
    module = _fresh(SERVICES[name])
    with TestClient(module.app) as client:
        client.get("/health")
        r = client.get(METRICS_PATH.get(name, "/metrics"))
        assert r.status_code == 200
        assert "c360_requests_total" in r.text
        assert "c360_artifact_loaded" in r.text


@pytest.fixture()
def bp1_loaded(tmp_path, monkeypatch, empty_root):
    module = _fresh(SERVICES["bp1"])
    joblib_path = _build_synthetic_bp1_bundle_file(tmp_path)
    monkeypatch.setattr(module, "_default_joblib_path", lambda: joblib_path)
    monkeypatch.setattr(module, "_default_metadata_path", lambda: tmp_path / "none.json")
    monkeypatch.setattr(
        module.prediction_monitor,
        "record_prediction_event",
        functools.partial(
            module.prediction_monitor.record_prediction_event, log_path=tmp_path / "events.jsonl"
        ),
    )
    return module, joblib_path


def test_ready_is_200_once_the_verified_bundle_is_loaded(bp1_loaded):
    module, _ = bp1_loaded
    with TestClient(module.app) as client:
        assert client.get("/ready").json() == {"ready": True, "service": "bp1"}


def test_a_tampered_bundle_is_refused_and_ready_stays_503(bp1_loaded):
    module, joblib_path = bp1_loaded
    joblib_path.write_bytes(joblib_path.read_bytes() + b"tampered")
    with TestClient(module.app, headers={"X-API-Key": TEST_API_KEY}) as client:
        ready = client.get("/ready")
        assert ready.status_code == 503
        assert ready.json()["reason"] == "model fingerprint mismatch - file refused"
        assert client.post("/predict", json={"texts": ["card lost"]}).status_code == 503
        assert 'c360_model_integrity_failures_total{service="bp1"}' in client.get("/metrics").text


def test_named_keys_rotate_and_the_single_key_still_works(bp1_loaded, monkeypatch):
    module, _ = bp1_loaded
    monkeypatch.setenv("C360_API_KEYS", "analyst-ui:key-one,batch-job:key-two")
    with TestClient(module.app) as client:
        body = {"texts": ["my card was stolen"]}
        assert client.post("/predict", json=body, headers={"X-API-Key": "key-one"}).status_code == 200
        assert client.post("/predict", json=body, headers={"X-API-Key": "key-two"}).status_code == 200
        assert client.post("/predict", json=body, headers={"X-API-Key": TEST_API_KEY}).status_code == 200
        assert client.post("/predict", json=body, headers={"X-API-Key": "key-three"}).status_code == 401
        assert client.post("/predict", json=body).status_code == 401
        metrics = client.get("/metrics").text
        assert 'c360_client_requests_total{client="analyst-ui",service="bp1"}' in metrics
        assert 'c360_unauthorised_total{service="bp1"}' in metrics


def test_named_keys_alone_are_enough_without_the_single_key(bp1_loaded, monkeypatch):
    module, _ = bp1_loaded
    monkeypatch.delenv("C360_API_KEY", raising=False)
    monkeypatch.setenv("C360_API_KEYS", "analyst-ui:key-one")
    with TestClient(module.app) as client:
        r = client.post("/predict", json={"texts": ["transfer"]}, headers={"X-API-Key": "key-one"})
        assert r.status_code == 200


def test_per_client_rate_limit_answers_429_with_retry_after(bp1_loaded, monkeypatch):
    module, _ = bp1_loaded
    monkeypatch.setenv("C360_RATE_LIMIT_RPS", "1")
    monkeypatch.setenv("C360_RATE_LIMIT_BURST", "2")
    with TestClient(module.app, headers={"X-API-Key": TEST_API_KEY}) as client:
        codes = [client.post("/predict", json={"texts": ["card"]}).status_code for _ in range(4)]
        assert codes[:2] == [200, 200]
        assert 429 in codes[2:]
        limited = client.post("/predict", json={"texts": ["card"]})
        assert limited.status_code == 429
        assert int(limited.headers["Retry-After"]) >= 1
        assert 'c360_rate_limited_total{client="default",service="bp1"}' in client.get("/metrics").text


def test_rate_limit_zero_disables_it(bp1_loaded, monkeypatch):
    module, _ = bp1_loaded
    monkeypatch.setenv("C360_RATE_LIMIT_RPS", "0")
    with TestClient(module.app, headers={"X-API-Key": TEST_API_KEY}) as client:
        assert all(client.post("/predict", json={"texts": ["card"]}).status_code == 200 for _ in range(30))


def test_logs_never_contain_keys_client_names_or_request_text(bp1_loaded, monkeypatch):
    module, _ = bp1_loaded
    monkeypatch.setenv("C360_API_KEYS", "secret-client-name:super-secret-key")
    platform_logger = logging.getLogger("c360.platform")
    buffer = io.StringIO()
    capture = logging.StreamHandler(buffer)
    capture.setFormatter(platform_logger.handlers[0].formatter)
    platform_logger.addHandler(capture)
    try:
        with TestClient(module.app) as client:
            client.post(
                "/predict",
                json={"texts": ["very private complaint text"]},
                headers={"X-API-Key": "super-secret-key"},
            )
            client.post("/predict", json={"texts": ["x"]}, headers={"X-API-Key": "wrong-key-value"})
    finally:
        platform_logger.removeHandler(capture)
    text = buffer.getvalue()
    assert '"message": "request"' in text
    for secret in (
        "super-secret-key",
        "secret-client-name",
        "very private complaint text",
        "wrong-key-value",
    ):
        assert secret not in text


def test_bp6_evidence_route_requires_a_key(empty_root):
    module = _fresh(SERVICES["bp6"])
    with TestClient(module.app) as client:
        assert client.get("/evidence").status_code == 401
        assert client.get("/evidence", headers={"X-API-Key": TEST_API_KEY}).status_code == 503
