"""Documented-threshold scorecard for the eight Customer360 business problems (BP1-BP8).

Customer360 never pre-registered ("froze") numeric acceptance criteria the way Corporate Credit Risk IQ did. This
module therefore uses only thresholds the repository already states - in notebooks, in the gate artifacts, or in
the shared rollup/readiness code - and labels the set "documented thresholds", never "frozen criteria". Every
criterion cites where its threshold is documented and which saved result its observed value is read from.

Standard library only (json/csv/pathlib): scripts/build_site.py imports it in a bare Python CI job.

    from reporting.c360_criteria import scorecard, totals
    rows = scorecard(ROOT)          # one dict per criterion
    met, total = totals(rows)       # e.g. (34, 36)
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

UNITS: dict[str, tuple[str, str]] = {
    "bp1": ("bp1_customer_intent_classification", "Customer Intent Classification"),
    "bp2": ("bp2_customer_friction_classification", "Customer Friction Classification"),
    "bp3": ("bp3_complaint_escalation_prediction", "Complaint Escalation Prediction"),
    "bp4": ("bp4_customer_journey_analytics", "Customer Journey Analytics"),
    "bp5": ("bp5_root_cause_driver_analytics", "Root-Cause and Driver Analytics"),
    "bp6": ("bp6_genai_resolution_assistant", "GenAI Resolution Assistant"),
    "bp7": ("bp7_customer_navigator_decision_engine", "Customer Navigator Decision Engine"),
    "bp8": ("bp8_executive_product_analytics", "Executive / Product Analytics"),
}
SET_LABEL = "documented thresholds"

# Where each threshold is written down in the repository (cited on every criterion).
DOC_GATE6 = (
    "gate6_governance_summary.json (pytest_all_passed / notebook_syntax_all_passed) + derive_bp1_bp2_tier()"
)
DOC_TOL = "src/deployment/readiness_verdict.py ACCURACY_TOLERANCE = 1e-4"
DOC_45 = "src/reporting/bp3_rollup_helpers.py / bp7_rollup_helpers.py FOUR_FIFTHS_RULE_THRESHOLD = 0.8"
DOC_PERF = "src/mlops/governance.py MODEL_PERFORMANCE_THRESHOLDS (registry promotion minimums)"
# Copied from src/mlops/governance.py MODEL_PERFORMANCE_THRESHOLDS (a test asserts they stay identical); kept here so
# this module stays standard-library only.
PERF_THRESHOLDS = {
    "bp1": {"held_out_test_accuracy": 0.80, "held_out_test_f1_macro": 0.78},
    "bp2": {"held_out_test_f1_macro": 0.43, "held_out_test_accuracy": 0.72},
    "bp3": {"held_out_test_roc_auc": 0.95, "held_out_test_recall": 0.90},
}
DOC_GROUND = "gate5_decision_layer_summary.json reason_code_grounding_failures (Gate 5 rule: must be 0)"


def artifact(root: Path, bp: str, name: str) -> Path:
    return Path(root) / "notebooks" / UNITS[bp][0] / "artifacts" / name


def _j(root: Path, bp: str, name: str) -> Any:
    return json.loads(artifact(root, bp, name).read_text(encoding="utf-8"))


def _csv(root: Path, bp: str, name: str) -> list[dict[str, str]]:
    with artifact(root, bp, name).open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _c(bp: str, cid: str, criterion: str, threshold: str, observed: Any, passed: bool, source: str, doc: str):
    return {
        "unit": bp.upper(),
        "id": f"{bp.upper()}-{cid}",
        "criterion": criterion,
        "threshold": threshold,
        "observed": str(observed),
        "result": "PASS" if passed else "FAIL",
        "source": source,
        "documented_in": doc,
    }


def _gate6(root: Path, bp: str) -> list[dict]:
    g = _j(root, bp, "gate6_governance_summary.json")
    failed = g["pytest_counts"]["failed"] if "pytest_counts" in g else g.get("pytest_n_failed")
    passed_n = g["pytest_counts"]["passed"] if "pytest_counts" in g else g.get("pytest_n_passed")
    return [
        _c(
            bp,
            "G6-TESTS",
            "Gate 6 test suite passes",
            "0 failed tests",
            f"{passed_n} passed, {failed} failed",
            bool(g["pytest_all_passed"]) and failed == 0,
            f"notebooks/{UNITS[bp][0]}/artifacts/gate6_governance_summary.json",
            DOC_GATE6,
        ),
        _c(
            bp,
            "G6-SYNTAX",
            "Gate 6 notebook syntax audit passes",
            "every notebook parses",
            "all passed" if g["notebook_syntax_all_passed"] else "failures",
            bool(g["notebook_syntax_all_passed"]),
            f"notebooks/{UNITS[bp][0]}/artifacts/gate6_governance_summary.json",
            DOC_GATE6,
        ),
    ]


def _perf(bp: str, observed: dict[str, float], source: str) -> list[dict]:
    return [
        _c(
            bp,
            f"PERF-{m.upper().replace('HELD_OUT_TEST_', '')}",
            f"Registry minimum: {m.replace('_', ' ')}",
            f">= {t:.2f}",
            f"{observed[m]:.4f}",
            observed[m] >= t,
            source,
            DOC_PERF,
        )
        for m, t in PERF_THRESHOLDS[bp].items()
    ]


def _bp1(root: Path) -> list[dict]:
    v = _j(root, "bp1", "gate4_statistical_validation.json")
    d = _j(root, "bp1", "gate5_decision_layer_summary.json")
    src4 = "notebooks/bp1_customer_intent_classification/artifacts/gate4_statistical_validation.json"
    src5 = "notebooks/bp1_customer_intent_classification/artifacts/gate5_decision_layer_summary.json"
    rep = _j(root, "bp1", "gate3_champion_test_classification_report.json")
    obs = {"held_out_test_accuracy": rep["accuracy"], "held_out_test_f1_macro": rep["macro avg"]["f1-score"]}
    src3 = "notebooks/bp1_customer_intent_classification/artifacts/gate3_champion_test_classification_report.json"
    return (
        _gate6(root, "bp1")
        + _perf("bp1", obs, src3)
        + [
            _c(
                "bp1",
                "G4-REPRO",
                "Gate 4 reproduces Gate 3 CV F1-macro",
                "|diff| <= 1e-4",
                v["consistency_check_diff"],
                abs(v["consistency_check_diff"]) <= 1e-4,
                src4,
                DOC_TOL,
            ),
            _c(
                "bp1",
                "G5-REPRO",
                "Gate 5 reproduces Gate 3 test accuracy",
                "|diff| <= 1e-4",
                d["accuracy_consistency_diff"],
                abs(d["accuracy_consistency_diff"]) <= 1e-4,
                src5,
                DOC_TOL,
            ),
            _c(
                "bp1",
                "G5-GROUND",
                "Every reason code grounded in the model",
                "0 grounding failures",
                d["reason_code_grounding_failures"],
                d["reason_code_grounding_failures"] == 0,
                src5,
                DOC_GROUND,
            ),
        ]
    )


def _bp2(root: Path) -> list[dict]:
    v = _j(root, "bp2", "gate4_statistical_validation.json")
    d = _j(root, "bp2", "gate5_decision_layer_summary.json")
    src4 = "notebooks/bp2_customer_friction_classification/artifacts/gate4_statistical_validation.json"
    src5 = "notebooks/bp2_customer_friction_classification/artifacts/gate5_decision_layer_summary.json"
    rep = _j(root, "bp2", "gate3_champion_test_classification_report.json")
    obs = {"held_out_test_accuracy": rep["accuracy"], "held_out_test_f1_macro": rep["macro avg"]["f1-score"]}
    src3 = "notebooks/bp2_customer_friction_classification/artifacts/gate3_champion_test_classification_report.json"
    return (
        _gate6(root, "bp2")
        + _perf("bp2", obs, src3)
        + [
            _c(
                "bp2",
                "G4-REPRO",
                "Gate 4 reproduces Gate 3 CV F1-macro",
                "|diff| <= 1e-4",
                v["consistency_check_diff"],
                abs(v["consistency_check_diff"]) <= 1e-4,
                src4,
                DOC_TOL,
            ),
            _c(
                "bp2",
                "G5-REPRO",
                "Gate 5 reproduces Gate 3 test accuracy",
                "|diff| <= 1e-4",
                d["accuracy_consistency_diff"],
                abs(d["accuracy_consistency_diff"]) <= 1e-4,
                src5,
                DOC_TOL,
            ),
            _c(
                "bp2",
                "G5-GROUND",
                "Every reason code grounded in the model",
                "0 grounding failures",
                d["reason_code_grounding_failures"],
                d["reason_code_grounding_failures"] == 0,
                src5,
                DOC_GROUND,
            ),
        ]
    )


def _bp3(root: Path) -> list[dict]:
    v = _j(root, "bp3", "gate4_statistical_validation.json")
    d = _j(root, "bp3", "gate5_decision_layer_summary.json")
    src4 = "notebooks/bp3_complaint_escalation_prediction/artifacts/gate4_statistical_validation.json"
    src5 = "notebooks/bp3_complaint_escalation_prediction/artifacts/gate5_decision_layer_summary.json"
    air = v["adverse_impact_ratio_tags"]
    obs = {
        "held_out_test_roc_auc": v["held_out_test_roc_auc_point_estimate"],
        "held_out_test_recall": v["held_out_test_recall_default_threshold"],
    }
    return (
        _gate6(root, "bp3")
        + _perf("bp3", obs, src4)
        + [
            _c(
                "bp3",
                "G4-REPRO",
                "Gate 4 reproduces Gate 3 CV average precision",
                "|diff| <= 1e-4",
                v["consistency_check_diff"],
                abs(v["consistency_check_diff"]) <= 1e-4,
                src4,
                DOC_TOL,
            ),
            _c(
                "bp3",
                "G5-REPRO",
                "Gate 5 reproduces Gate 3 held-out PR-AUC",
                "|diff| <= 1e-4",
                d["pr_auc_consistency_diff"],
                abs(d["pr_auc_consistency_diff"]) <= 1e-4,
                src5,
                DOC_TOL,
            ),
            _c(
                "bp3",
                "G5-GROUND",
                "Every reason code grounded in the model",
                "0 grounding failures",
                d["reason_code_grounding_failures"],
                d["reason_code_grounding_failures"] == 0,
                src5,
                DOC_GROUND,
            ),
            _c(
                "bp3",
                "FAIR-45",
                "Four-fifths rule on the Tags groups",
                "selection-rate ratio >= 0.80",
                f"{air:.3f}",
                air >= 0.8,
                src4,
                DOC_45,
            ),
        ]
    )


def _bp4(root: Path) -> list[dict]:
    d = _j(root, "bp4", "gate5_decision_layer_summary.json")
    bench = _csv(root, "bp4", "gate3_benchmark_results.csv")
    src5 = "notebooks/bp4_customer_journey_analytics/artifacts/gate5_decision_layer_summary.json"
    src3 = "notebooks/bp4_customer_journey_analytics/artifacts/gate3_benchmark_results.csv"
    n_ok = sum(1 for r in bench if r["status"] == "CORRECT")
    return _gate6(root, "bp4") + [
        _c(
            "bp4",
            "G3-CORRECT",
            "Every aggregation candidate returns the reference result",
            "all candidates CORRECT",
            f"{n_ok} of {len(bench)} CORRECT",
            n_ok == len(bench),
            src3,
            "gate3_benchmark_results.csv status column (Gate 3 correctness gate)",
        ),
        _c(
            "bp4",
            "G5-COVER",
            "Clusters cover every complaint row of Gate 1",
            "rows covered == Gate 1 rows",
            f"{d['total_rows_covered_check']:,}",
            bool(d["total_rows_covered_matches_gate1"]),
            src5,
            "gate5_decision_layer_summary.json total_rows_covered_matches_gate1",
        ),
        _c(
            "bp4",
            "G5-GROUND",
            "Every reason code grounded",
            "0 grounding failures",
            d["grounding_failures"],
            d["grounding_failures"] == 0,
            src5,
            DOC_GROUND,
        ),
    ]


def _bp5(root: Path) -> list[dict]:
    g = _j(root, "bp5", "gate6_governance_summary.json")
    src = "notebooks/bp5_root_cause_driver_analytics/artifacts/gate6_governance_summary.json"
    doc = "bp5 Gate 4 notebook GATE4_AUC_TOLERANCE = 0.01 (re-fit ROC-AUC must match Gate 3)"
    out = _gate6(root, "bp5")
    for k, ok in g["gate4_reconfirms_gate3_per_outcome"].items():
        n = k.split("_")[1]
        out.append(
            _c(
                "bp5",
                f"G4-REPRO-O{n}",
                f"Gate 4 re-fit reproduces Gate 3 champion, outcome {n}",
                "|ROC-AUC diff| <= 0.01",
                "reconfirmed" if ok else "not reconfirmed",
                bool(ok),
                src,
                doc,
            )
        )
    out.append(
        _c(
            "bp5",
            "G3-BAR",
            "Barred (protected-adjacent) fields stay barred",
            "bar never relaxed",
            "not relaxed" if not g["barred_fields_bar_relaxed"] else "relaxed",
            not g["barred_fields_bar_relaxed"],
            src,
            "bp5 policy.json / gate3_barred_field_diagnostics.json",
        )
    )
    return out


def _bp6(root: Path) -> list[dict]:
    pii = _j(root, "bp6", "gate2_pii_screening_report.json")
    iv = _j(root, "bp6", "gate4_independent_validation_record.json")
    hr = _j(root, "bp6", "gate5_recommendation_pending_human_review.json")
    g = _j(root, "bp6", "gate6_governance_summary.json")
    a = "notebooks/bp6_genai_resolution_assistant/artifacts/"
    return _gate6(root, "bp6") + [
        _c(
            "bp6",
            "G2-PII",
            "No PII in the evidence text sent to the model",
            "0 rows flagged",
            f"{pii['n_rows_flagged']} of {pii['n_rows_screened']:,}",
            pii["n_rows_flagged"] == 0,
            a + "gate2_pii_screening_report.json",
            "bp6 policy.json GenAI governance policy (PII screen)",
        ),
        _c(
            "bp6",
            "G4-REPRO",
            "Gate 4 independently reproduces Gate 3 coverage",
            "exact match",
            iv["gate4_independently_reproduced_coverage"],
            bool(iv["coverage_reproduces_exactly"]),
            a + "gate4_independent_validation_record.json",
            "gate4_independent_validation_record.json",
        ),
        _c(
            "bp6",
            "G5-UDAAP",
            "UDAAP language check on generated text",
            "0 failing sentences",
            hr["udaap_check"]["n_sentences_failing"],
            bool(hr["udaap_check"]["passed"]),
            a + "gate5_recommendation_pending_human_review.json",
            "bp6 policy.json (UDAAP review)",
        ),
        _c(
            "bp6",
            "G5-HITL",
            "Human approval before any recommendation is used",
            "auto_applied == false",
            hr["approval_status"],
            hr["human_in_the_loop_required"] and not hr["auto_applied"],
            a + "gate5_recommendation_pending_human_review.json",
            "bp6 policy.json scope_definition.purpose",
        ),
        _c(
            "bp6",
            "G6-API",
            "FastAPI self-test returns the saved recommendation",
            "identical",
            "identical" if g["fastapi_self_test_identical"] else "different",
            bool(g["fastapi_self_test_identical"]),
            a + "gate6_governance_summary.json",
            "gate6_governance_summary.json fastapi_self_test_identical",
        ),
    ]


def _bp7(root: Path) -> list[dict]:
    s = _j(root, "bp7", "gate5_decision_layer_summary.json")
    g = _j(root, "bp7", "gate6_governance_summary.json")
    a = "notebooks/bp7_customer_navigator_decision_engine/artifacts/"
    air = s["disparate_impact_audit"]["adverse_impact_ratio"]
    cc = s["cross_checks_vs_gate3_gate4"]
    dec = s["contribution_decomposition_summary"]
    return _gate6(root, "bp7") + [
        _c(
            "bp7",
            "FAIR-45",
            "Four-fifths rule on the full scored population",
            "selection-rate ratio >= 0.80",
            f"{air:.3f}",
            air >= 0.8,
            a + "gate5_decision_layer_summary.json",
            DOC_45,
        ),
        _c(
            "bp7",
            "G5-COVER",
            "Every in-scope complaint receives a decision",
            "coverage 100%",
            f"{s['champion_stats']['coverage_pct']}%",
            s["champion_stats"]["coverage_pct"] == 100.0,
            a + "gate5_decision_layer_summary.json",
            "bp7 policy.json output_fields (one decision per complaint)",
        ),
        _c(
            "bp7",
            "G5-REPRO",
            "Gate 5 matches Gate 3/4 on all four cross-checks",
            "4 of 4 match",
            f"{sum(bool(v) for v in cc.values())} of {len(cc)}",
            all(cc.values()),
            a + "gate5_decision_layer_summary.json",
            "bp7 Gate 4 notebook TOLERANCE = 1e-6",
        ),
        _c(
            "bp7",
            "G4-DECOMP",
            "Score equals the sum of its per-BP contributions",
            "max error within 1e-6",
            dec["max_abs_reconstruction_error"],
            bool(dec["reconstruction_exact_within_tolerance"]),
            a + "gate5_decision_layer_summary.json",
            "bp7 Gate 4 notebook TOLERANCE = 1e-6",
        ),
        _c(
            "bp7",
            "G6-API",
            "FastAPI self-test passes every check",
            "all checks pass",
            "all passed" if g["fastapi_self_test_all_checks_passed"] else "failures",
            bool(g["fastapi_self_test_all_checks_passed"]),
            a + "gate6_governance_summary.json",
            "gate6_governance_summary.json fastapi_self_test_all_checks_passed",
        ),
    ]


def _bp8(root: Path) -> list[dict]:
    g2 = _j(root, "bp8", "gate2_gold_table_manifest.json")
    g3 = _j(root, "bp8", "gate3_decision_engine_kpi_manifest.json")
    a = "notebooks/bp8_executive_product_analytics/artifacts/"
    names = [t["filename"] if isinstance(t, dict) else Path(str(t)).name for t in g2["gold_tables_written"]]
    names += [t["filename"] for t in g3["gold_tables_written"]]
    present = sum(1 for n in names if (Path(root) / "powerbi" / "gold_tables" / n).exists())
    up = g2["upstream_bp_status"]
    n6 = sum(1 for v in up.values() if v.get("gate6_reached"))
    return [
        _c(
            "bp8",
            "G1-UPSTREAM",
            "Every upstream BP reached Gate 6 before aggregation",
            "7 of 7",
            f"{n6} of {len(up)}",
            n6 == len(up),
            a + "gate2_gold_table_manifest.json",
            "bp8 policy.json aggregation_scope_definition",
        ),
        _c(
            "bp8",
            "G2-GOLD",
            "Every Gold table in the manifests is committed",
            "all present",
            f"{present} of {len(names)}",
            present == len(names),
            a + "gate2/gate3 manifests + powerbi/gold_tables/",
            "bp8 policy.json power_bi_layer_scope",
        ),
        _c(
            "bp8",
            "G3-UNTOUCHED",
            "Gate 3 left the Gate 1/2 files unchanged",
            "verified untouched",
            "verified" if g3["gate1_gate2_files_verified_untouched"] else "changed",
            bool(g3["gate1_gate2_files_verified_untouched"]),
            a + "gate3_decision_engine_kpi_manifest.json",
            "gate3_decision_engine_kpi_manifest.json gate1_gate2_files_verified_untouched",
        ),
    ]


BUILDERS = {
    "bp1": _bp1,
    "bp2": _bp2,
    "bp3": _bp3,
    "bp4": _bp4,
    "bp5": _bp5,
    "bp6": _bp6,
    "bp7": _bp7,
    "bp8": _bp8,
}


def scorecard(root: Path, bp: str | None = None) -> list[dict]:
    units = [bp] if bp else list(UNITS)
    return [row for u in units for row in BUILDERS[u](Path(root))]


def totals(rows: list[dict]) -> tuple[int, int]:
    return sum(1 for r in rows if r["result"] == "PASS"), len(rows)


def per_unit(root: Path) -> dict[str, tuple[int, int]]:
    return {bp: totals(scorecard(root, bp)) for bp in UNITS}
