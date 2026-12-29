"""
src/services/bp1_inference_service.py — Customer360 Navigator

BP1 (Customer Intent Classification) FastAPI inference service - Hardening Step 3. Self-contained
and independently deployable (run with `uvicorn services.bp1_inference_service:app`), mirroring
the AMEX RiskIQ platform's own established one-service-file-per-problem pattern so Step 5's Docker
packaging can give this its own self-contained container exactly the way AMEX's Problems 3/4/5
each did.

Loads the champion model bundle persisted by
notebooks/bp1_customer_intent_classification/bp1_customer_intent_classification_model_persistence.ipynb
(Hardening Step 2) at startup via src/services/service_common.py (shared with BP2's service,
HYPER). Never fabricates a prediction: if that notebook has not yet been run for real, the service
still starts (so it can be health-checked and diagnosed) but serves 503 on /predict with a message
naming exactly what to run.
"""

from __future__ import annotations

import logging
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

_THIS_FILE_SRC_DIR = Path(__file__).resolve().parents[1]
if str(_THIS_FILE_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_FILE_SRC_DIR))

from models.model_persistence import predict_bp1  # noqa: E402
from monitoring import prediction_monitor  # noqa: E402
from services.platform_security import install_platform  # noqa: E402
from services.service_auth import require_api_key  # noqa: E402
from services.service_common import (  # noqa: E402
    HealthResponse,
    ModelBundleHandle,
    build_health_response,
    resolve_project_root,
    top3_from_proba,
)
from services.serving_contracts import (  # noqa: E402
    get_correlation_id,
    install_serving_contracts,
    log_event,
)

BP_ID = "bp1"
MAX_BATCH_SIZE = 100

_handle: Optional[ModelBundleHandle] = None
_logger = logging.getLogger("services.bp1_inference_service")


def _default_joblib_path() -> Path:
    """Never hardcodes a real local machine path (the exact privacy/portability bug found and
    fixed on the AMEX RiskIQ platform's own equivalent service) - always resolved relative to the
    project root, itself resolved without any hardcoded absolute path."""
    project_root = resolve_project_root()
    return project_root / "models" / "bp1_customer_intent_classification" / "bp1_champion_pipeline.joblib"


def _default_metadata_path() -> Path:
    project_root = resolve_project_root()
    return project_root / "models" / "bp1_customer_intent_classification" / "bp1_model_metadata.json"


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _handle
    _handle = ModelBundleHandle(BP_ID, _default_joblib_path(), _default_metadata_path())
    yield


app = FastAPI(
    title="Customer360 Navigator - BP1 Customer Intent Classification",
    description="Predicts a customer's BANKING77 intent class from raw complaint/message text.",
    version="0.1.0",
    lifespan=lifespan,
)

install_platform(
    app,
    service=BP_ID,
    ready=lambda: _handle.ready() if _handle is not None else (False, "starting"),
)

# Phase H: centralized model serving contracts (src/services/serving_contracts.py) - additive,
# header-only (X-Correlation-ID, X-API-Version); does not change any response model above or
# below this line. BP1 is this phase's reference-instance wiring (see serving_contracts.py's own
# module docstring); generalizing to BP2-BP8 is an explicit, disclosed follow-up.
install_serving_contracts(app, api_version="1.0")


class BP1PredictRequest(BaseModel):
    texts: list[str] = Field(
        min_length=1,
        max_length=MAX_BATCH_SIZE,
        description=f"Raw customer message texts to classify (1-{MAX_BATCH_SIZE} per request).",
    )

    @field_validator("texts")
    @classmethod
    def _no_blank_texts(cls, v: list[str]) -> list[str]:
        for t in v:
            if not t or not t.strip():
                raise ValueError("texts must not contain empty or whitespace-only strings.")
        return v


class BP1Prediction(BaseModel):
    text: str
    predicted_label: str
    confidence: float
    rank2_label: str
    rank2_confidence: float
    rank3_label: str
    rank3_confidence: float


class BP1PredictResponse(BaseModel):
    champion_model: str
    n_classes: int
    predictions: list[BP1Prediction]


@app.get("/", tags=["meta"])
def root():
    return {
        "service": "bp1_customer_intent_classification",
        "docs": "/docs",
        "health": "/health",
        "predict": "/predict",
    }


@app.get("/health", response_model=HealthResponse, tags=["meta"])
def health():
    return build_health_response(_handle)


@app.post(
    "/predict",
    response_model=BP1PredictResponse,
    tags=["inference"],
    dependencies=[Depends(require_api_key)],
)
def predict(
    request: BP1PredictRequest,
    correlation_id: str = Depends(get_correlation_id),
):
    if _handle is None or not _handle.is_loaded:
        error = _handle.error if _handle is not None else "Model handle not initialized."
        raise HTTPException(status_code=503, detail=f"BP1 model is not loaded: {error}")

    start_time = time.perf_counter()
    result = predict_bp1(_handle.bundle, request.texts)
    batch_latency_ms = (time.perf_counter() - start_time) * 1000.0
    class_names = result["class_names"]
    probabilities = np.asarray(result["probabilities"])

    predictions = []
    for text, proba_row in zip(request.texts, probabilities):
        label1, conf1, label2, conf2, label3, conf3 = top3_from_proba(proba_row, class_names)
        predictions.append(
            BP1Prediction(
                text=text,
                predicted_label=label1,
                confidence=round(conf1, 6),
                rank2_label=label2,
                rank2_confidence=round(conf2, 6),
                rank3_label=label3,
                rank3_confidence=round(conf3, 6),
            )
        )

    # Real monitoring write-through (Phase G): one prediction_monitor event per prediction in
    # this batch, using the batch's own measured wall-clock latency for every event (per-item
    # latency within a single predict_bp1() call is not separable - this is documented, not
    # claimed as per-item timing). model_version is the champion joblib's own SHA-256 (the most
    # honest available version identifier - no MLflow version is wired into serving today).
    # Wrapped in try/except so a monitoring-write failure (e.g. a permissions problem on the
    # governance/ directory) can NEVER break the real HTTP response this endpoint owes the
    # caller - monitoring is best-effort observability, not a dependency of inference.
    try:
        model_version = (_handle.metadata or {}).get("joblib_sha256") or "unknown"
        for prediction in predictions:
            prediction_monitor.record_prediction_event(
                BP_ID,
                model_version,
                batch_latency_ms,
                prediction.predicted_label,
            )
        log_event(
            _logger,
            bp_id=BP_ID,
            event="predict_succeeded",
            correlation_id=correlation_id,
            n_predictions=len(predictions),
            latency_ms=round(batch_latency_ms, 3),
        )
    except Exception:  # noqa: BLE001 - deliberately broad: ANY monitoring/logging failure must
        # degrade silently from the caller's point of view, never surface as a 5xx on a real
        # prediction.
        pass  # nosec B110 - intentional: monitoring/structured-logging is best-effort
        # observability, never a dependency of inference; the failure itself is swallowed by
        # design, not hidden by accident.

    return BP1PredictResponse(
        champion_model=_handle.bundle["champion_name"],
        n_classes=len(class_names),
        predictions=predictions,
    )
