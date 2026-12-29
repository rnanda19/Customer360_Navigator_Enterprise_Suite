"""Register the Customer360 Navigator champion bundles (BP1-BP3) in an MLflow model registry, from saved results.

Reads only what the notebooks already produced - each problem's headline metrics and governance tier
(through scripts/build_site.py, the same reader the site and README use) and the persisted champion bundle under
models/ - so it re-estimates nothing. One MLflow run per problem records the metrics, the tier as tags and the
bundle as an artifact; the registry version then gets an alias that FOLLOWS THE GOVERNANCE VERDICT:
    RECOMMENDED FOR PRODUCTION                -> "champion"
    CONDITIONAL - GOVERNANCE REVIEW REQUIRED  -> "conditional"     (BP3 today: the disclosed fairness finding)
    anything else                             -> "decision-support"
A bundle labelled synthetic_fixture (scripts/make_ci_fixtures.py) is refused - only real, fingerprint-verified
bundles are registered. The bundles are gitignored; run this where the persistence notebooks ran.

    pip install -r requirements-ops.txt
    python mlops/register_model.py --plan                       # what would be registered, with which alias
    python mlops/register_model.py                              # local registry: mlops/mlflow.db
    mlflow ui --backend-store-uri sqlite:///mlops/mlflow.db      # browse at http://127.0.0.1:5000

Set MLFLOW_TRACKING_URI to use a shared tracking server instead. The older src/mlops/ promotion/rollback mechanics
(champion-challenger, approval, audit log) are unchanged and remain the path for promoting a NEW candidate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")  # no usage data leaves the institution
os.environ.setdefault("DO_NOT_TRACK", "1")

BUNDLES = {
    "bp1": (
        "models/bp1_customer_intent_classification/bp1_champion_pipeline.joblib",
        "bp1_model_metadata.json",
    ),
    "bp2": (
        "models/bp2_customer_friction_classification/bp2_champion_bundle.joblib",
        "bp2_model_metadata.json",
    ),
    "bp3": (
        "models/bp3_complaint_escalation_prediction/bp3_champion_bundle.joblib",
        "bp3_model_metadata.json",
    ),
}


def alias_for(tier: str) -> str:
    if tier == "RECOMMENDED FOR PRODUCTION":
        return "champion"
    if tier.startswith("CONDITIONAL"):
        return "conditional"
    return "decision-support"


def summarise() -> list[dict[str, Any]]:
    import build_site

    r = build_site.results()
    out = []
    for bp, value, label, note in r["bps"]:
        if bp not in BUNDLES:
            continue
        rel, meta_name = BUNDLES[bp]
        path = ROOT / rel
        meta_path = path.parent / meta_name
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        status = "ready"
        if not path.exists():
            status = "bundle missing (gitignored - run the persistence notebook)"
        elif meta.get("synthetic_fixture"):
            status = "refused: synthetic CI fixture, not a trained model"
        out.append(
            {
                "bp": bp,
                "name": f"customer360-{bp}-{build_site.BP[bp][0].split('_', 1)[1].replace('_', '-')}",
                "tier": r["tiers"][bp],
                "alias": alias_for(r["tiers"][bp]),
                "metric": {label.replace(" ", "_").replace("-", "_"): float(value.replace(",", ""))},
                "note": note,
                "bundle": rel,
                "folder": build_site.BP[bp][0],
                "status": status,
            }
        )
    return out


def register(tracking_uri: str, experiment: str = "customer360-navigator") -> list[dict[str, Any]]:
    import mlflow
    from mlflow.tracking import MlflowClient

    from models.model_persistence import verify_bundle_file

    mlflow.set_tracking_uri(tracking_uri)
    if mlflow.get_experiment_by_name(experiment) is None:
        mlflow.create_experiment(experiment, artifact_location=(ROOT / "mlops" / "mlruns").as_uri())
    mlflow.set_experiment(experiment)
    client = MlflowClient()
    done = []
    for s in summarise():
        if s["status"] != "ready":
            print(f"{s['bp']}: skipped - {s['status']}")
            continue
        path = ROOT / s["bundle"]
        meta_path = path.parent / BUNDLES[s["bp"]][1]
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        verify_bundle_file(path, meta.get("joblib_sha256"))  # refuses a changed or unfingerprinted bundle
        tags = {
            "governance_tier": s["tier"],
            "context": s["note"][:250],
            "data": "CFPB complaints / Banking77 (public)",
        }
        with mlflow.start_run(run_name=f"{s['bp']} champion") as run:
            mlflow.log_params(
                {"bundle": s["bundle"], "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            )
            mlflow.log_metrics(s["metric"])
            mlflow.set_tags(tags)
            mlflow.log_artifact(str(path), artifact_path="model")
            card = ROOT / "reports" / s["folder"] / "MODEL_CARD.md"
            if card.exists():
                mlflow.log_artifact(str(card), artifact_path="governance")
            source = f"{run.info.artifact_uri}/model"
        try:
            client.create_registered_model(
                s["name"], description=f"Customer360 Navigator {s['bp'].upper()} champion"
            )
        except Exception:  # noqa: BLE001  # nosec B110 - already registered on a previous run
            pass
        mv = client.create_model_version(s["name"], source=source, run_id=run.info.run_id, tags=tags)
        client.set_registered_model_alias(s["name"], s["alias"], mv.version)
        print(f"{s['name']} v{mv.version} @{s['alias']} ({s['tier']})")
        done.append({"model": s["name"], "version": mv.version, "alias": s["alias"]})
    return done


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    default = os.environ.get("MLFLOW_TRACKING_URI", f"sqlite:///{(ROOT / 'mlops' / 'mlflow.db').as_posix()}")
    ap.add_argument("--tracking-uri", default=default)
    ap.add_argument("--plan", action="store_true", help="print what would be registered and exit")
    a = ap.parse_args()
    if a.plan:
        for s in summarise():
            print(f"{s['bp']}: {s['name']} @{s['alias']} <- {s['tier']} | {s['status']}")
        return
    register(a.tracking_uri)


if __name__ == "__main__":
    main()
