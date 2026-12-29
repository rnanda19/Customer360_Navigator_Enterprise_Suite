"""Write SYNTHETIC, clearly labelled CI fixture artifacts for the four services whose real artifacts are
gitignored (BP1-BP3 model bundles, BP4 decision-artifact Parquet index).

Why this exists: the real trained bundles and the BP4 index only exist on the machine that ran the persistence
notebooks (models/**/*.joblib and *.parquet are gitignored by design). CI still has to prove that each container
builds, verifies its fingerprint, turns /ready green, authenticates, rate-limits and stays under the latency
objective. These fixtures are fitted for real through the project's own save_model_bundle() code path on a
handful of SYNTHETIC rows - they are not the project's models, carry no project data, and every one is labelled
`synthetic_fixture: true` in its metadata and champion name. None is ever committed (they sit under the
gitignored models/ folder) and the script refuses to overwrite a real bundle that is already there.

    python scripts/make_ci_fixtures.py            # writes models/bp1..bp4 fixtures
    python scripts/make_ci_fixtures.py --check    # exit 1 if any fixture is missing
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

LABEL = "SYNTHETIC_CI_FIXTURE"
TARGETS = {
    "bp1": ROOT / "models/bp1_customer_intent_classification/bp1_champion_pipeline.joblib",
    "bp2": ROOT / "models/bp2_customer_friction_classification/bp2_champion_bundle.joblib",
    "bp3": ROOT / "models/bp3_complaint_escalation_prediction/bp3_champion_bundle.joblib",
    "bp4": ROOT / "models/bp4_customer_journey_analytics/bp4_decision_artifact_index.parquet",
}
METADATA = {
    "bp1": "bp1_model_metadata.json",
    "bp2": "bp2_model_metadata.json",
    "bp3": "bp3_model_metadata.json",
    "bp4": "bp4_decision_artifact_metadata.json",
}


def _is_real(path: Path, meta_name: str) -> bool:
    meta = path.parent / meta_name
    if not path.exists():
        return False
    if not meta.exists():
        return True  # an unlabelled file is treated as real and left alone
    try:
        return not json.loads(meta.read_text(encoding="utf-8")).get("synthetic_fixture", False)
    except ValueError:
        return True


def _write_meta(bp: str, path: Path, extra: dict) -> None:
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    meta = {
        "synthetic_fixture": True,
        "label": LABEL,
        "warning": (
            "Synthetic CI fixture fitted on invented rows - NOT the project's trained model and NOT project data."
        ),
        "bp_id": bp,
        "joblib_sha256": digest if path.suffix == ".joblib" else None,
        "artifact_sha256": digest,
        **extra,
    }
    (path.parent / METADATA[bp]).write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")


def _structured_bundle(bp: str):
    import numpy as np
    import pandas as pd
    from sklearn.compose import ColumnTransformer
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import LabelEncoder, OneHotEncoder

    if bp == "bp2":
        from features.bp2_friction_features import COMPANY_COL, FEATURE_COLS_CATEGORICAL
    else:
        from features.bp3_escalation_features import COMPANY_COL, FEATURE_COLS_CATEGORICAL

    cats = list(FEATURE_COLS_CATEGORICAL)
    rng = np.random.default_rng(0)
    n = 40
    X = pd.DataFrame({c: rng.choice(["synthetic_a", "synthetic_b"], size=n) for c in cats})
    X[COMPANY_COL] = ["Synthetic Bank A", "Synthetic Bank B"] * (n // 2)
    freq = X[COMPANY_COL].value_counts(normalize=True).to_dict()
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), cats)], remainder="drop")
    X_ohe = pre.fit_transform(X[cats])
    X_ohe = X_ohe.toarray() if hasattr(X_ohe, "toarray") else np.asarray(X_ohe)
    X_full = np.hstack([X_ohe, X[COMPANY_COL].map(freq).to_numpy().reshape(-1, 1)])
    bundle = {
        "bp_id": bp,
        "champion_name": f"{LABEL}_logistic_regression",
        "preprocessor": pre,
        "company_freq_map": freq,
        "feature_cols_categorical": cats,
        "company_col": COMPANY_COL,
        "needs_dense": True,
        "metadata": {"synthetic_fixture": True},
    }
    if bp == "bp2":
        labels = pd.Series(
            ["SYNTHETIC_LOW", "SYNTHETIC_MEDIUM", "SYNTHETIC_HIGH", "SYNTHETIC_CRITICAL"] * (n // 4)
        )
        enc = LabelEncoder().fit(labels)
        bundle["classifier"] = LogisticRegression(max_iter=1000).fit(X_full, enc.transform(labels))
        bundle["label_encoder"] = enc
        bundle["class_names"] = list(enc.classes_)
    else:
        y = np.array([0, 1] * (n // 2))
        bundle["classifier"] = LogisticRegression(max_iter=1000).fit(X_full, y)
        bundle["class_names"] = ["0", "1"]
    return bundle, cats, COMPANY_COL


def build_bp1(path: Path) -> dict:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import LabelEncoder

    from models.model_persistence import save_model_bundle

    texts = [
        "synthetic message about a lost card",
        "synthetic message my card was stolen",
        "synthetic message about a pending transfer",
        "synthetic message the transfer has not arrived",
        "synthetic message about an unexpected fee",
        "synthetic message why was i charged a fee",
    ]
    labels = [
        "synthetic_card",
        "synthetic_card",
        "synthetic_transfer",
        "synthetic_transfer",
        "synthetic_fee",
        "synthetic_fee",
    ]
    enc = LabelEncoder().fit(labels)
    pipe = Pipeline([("tfidf", TfidfVectorizer()), ("clf", LogisticRegression(max_iter=1000))]).fit(
        texts, enc.transform(labels)
    )
    bundle = {
        "bp_id": "bp1",
        "champion_name": f"{LABEL}_logistic_regression",
        "pipeline": pipe,
        "label_encoder": enc,
        "class_names": list(enc.classes_),
        "metadata": {"synthetic_fixture": True},
    }
    save_model_bundle(bundle, path)
    return {"champion_model": bundle["champion_name"], "n_classes": len(enc.classes_)}


def build_structured(bp: str, path: Path) -> dict:
    from models.model_persistence import save_model_bundle

    bundle, cats, company = _structured_bundle(bp)
    save_model_bundle(bundle, path)
    return {"champion_model": bundle["champion_name"], "request_columns": cats + [company]}


def build_bp4(path: Path) -> dict:
    import polars as pl

    rows = []
    tiers = [("HIGH", 3), ("MEDIUM", 2), ("LOW", 1), ("NONE", 0)]
    for i in range(200):
        tier, score = tiers[i % 4]
        rows.append(
            {
                "Company": f"Synthetic Bank {i % 10}",
                "Product": f"Synthetic product {i % 5}",
                "Sub-product": f"Synthetic sub-product {i % 3}",
                "Issue": f"Synthetic issue {i}",
                "Sub-issue": "MISSING_SUB_ISSUE",
                "n_complaints_total": 1 + i,
                "first_complaint_date": "2024-01-01",
                "last_complaint_date": "2024-06-01",
                "n_active_months": 1 + i % 6,
                "avg_response_lag_days": float(i % 7),
                "banking77_coverage_fraction": 0.0,
                "is_recurring_cluster": score >= 2,
                "recurring_flag": score >= 2,
                "elevated_lag_flag": score >= 3,
                "high_volume_flag": score >= 1,
                "review_priority_score": score,
                "review_priority_tier": tier,
                "reason_codes": "SYNTHETIC",
                "reason_evidence": "synthetic CI fixture row",
            }
        )
    frame = pl.DataFrame(rows).with_columns(
        [pl.col(c).str.strptime(pl.Date, "%Y-%m-%d") for c in ("first_complaint_date", "last_complaint_date")]
    )
    frame = frame.sort(["Company", "Product", "Sub-product", "Issue", "Sub-issue"])
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.write_parquet(path)
    first = frame.row(0, named=True)
    return {
        "n_rows": frame.height,
        "sample_cluster_key": {
            k: first[k] for k in ("Company", "Product", "Sub-product", "Issue", "Sub-issue")
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        missing = [bp for bp, p in TARGETS.items() if not p.exists()]
        print("missing:", missing or "none")
        return 1 if missing else 0
    builders = {
        "bp1": build_bp1,
        "bp2": lambda p: build_structured("bp2", p),
        "bp3": lambda p: build_structured("bp3", p),
        "bp4": build_bp4,
    }
    for bp, path in TARGETS.items():
        if _is_real(path, METADATA[bp]):
            print(f"{bp}: real artifact present at {path.relative_to(ROOT)} - left untouched")
            continue
        extra = builders[bp](path)
        _write_meta(bp, path, extra)
        print(f"{bp}: wrote {LABEL} {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
