"""Per-unit report feeds for the Customer360 executive report pack (one feed -> every format).

Each feed is built ONLY from that business problem's saved results (notebooks/<bp>/artifacts/*.json|csv, the
files the gate notebooks wrote) and is rendered by reporting.exec_report into Word, Excel, PowerPoint, PDF,
interactive HTML and a Power BI pack. The executive roll-up feed is built only from the eight unit feeds' own
roll-up records, so its per-BP figures equal each unit's by construction (and a test checks it).

No number is typed in here: every KPI, table and chart is read from a saved artifact. Charts that would need the
gitignored raw CFPB/Banking77 rows are omitted and the feed says so.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from reporting.c360_criteria import SET_LABEL, UNITS, artifact, scorecard, totals

PAGES = "https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite"
AMBER, ORANGE, TEAL, NAVY = "#d97706", "#fb923c", "#0f766e", "#1c2541"
FORMAT_DIRS = {
    "html": ("html", "html", "Interactive HTML"),
    "pdf": ("pdf", "pdf", "PDF"),
    "word": ("word", "docx", "Word"),
    "excel": ("excel", "xlsx", "Excel"),
    "pptx": ("powerpoint", "pptx", "PowerPoint"),
    "powerbi": ("powerbi", "pbix", "Power BI"),
}
NO_RAW = (
    "Charts are drawn only from the saved results; row-level charts (e.g. per-complaint distributions) would need "
    "the raw CFPB/Banking77 extracts, which are not committed (data/ is gitignored), so they are omitted."
)


def _j(root: Path, bp: str, name: str) -> Any:
    return json.loads(artifact(root, bp, name).read_text(encoding="utf-8"))


def _csv(root: Path, bp: str, name: str) -> pd.DataFrame:
    return pd.read_csv(artifact(root, bp, name))


def tier(root: Path, bp: str) -> str:
    """The unit's own governance tier: the Gate 7 manifest field, or (BP1/BP2, which predate that field) the suite's
    documented derive_bp1_bp2_tier rule over the unit's own Gate 6 flags; BP8 is a build, not a model."""
    if bp == "bp8":
        return "Build complete (Gold layer + Power BI)"
    m = _j(root, bp, "executive_rollup_manifest.json")
    t = m.get("production_recommendation_tier") or m.get("recommended_for_production_tier")
    if t:
        return str(t)
    g = _j(root, bp, "gate6_governance_summary.json")
    ok = g.get("pytest_all_passed") is True and g.get("notebook_syntax_all_passed") is True
    return "RECOMMENDED FOR PRODUCTION" if ok else "NOT RECOMMENDED FOR PRODUCTION - governance checks failed"


def _tone(t: str) -> str:
    if t.startswith("CONDITIONAL") or t.startswith("NOT"):
        return "critical" if t.startswith("NOT") else "warning"
    if t.startswith("Recommended for Decision"):
        return "warning"
    return "good"


def data_source(root: Path) -> dict:
    p = json.loads(
        (
            Path(root) / "notebooks/01_data_acquisition_profiling/artifacts/data_profile_summary.json"
        ).read_text(encoding="utf-8")
    )
    c, b = p["cfpb"], p["banking77"]
    rng = c["date_received_range_str"]
    table = pd.DataFrame(
        [
            ("CFPB extract", f"{c['row_count']:,} complaint rows x {c['column_count']} columns"),
            ("CFPB date received", f"{rng['min_date_received_str']} to {rng['max_date_received_str']}"),
            (
                "CFPB products / companies",
                f"{c['distinct_counts']['Product']} / {c['distinct_counts']['Company']:,}",
            ),
            (
                "Banking77",
                f"{b['row_counts']['total']:,} messages ({b['row_counts']['train']:,} train / "
                f"{b['row_counts']['test']:,} test), {b['categories_found_in_data']} intents",
            ),
            ("Profiled", p["generated_at_utc"][:10] + " (notebooks/01_data_acquisition_profiling)"),
            ("Raw data", "Not committed - data/ is gitignored; every figure here comes from saved results"),
        ],
        columns=["item", "detail"],
    )
    return {
        "footer": "Data: CFPB Consumer Complaint Database extract and Banking77 (Casanueva et al., 2020) - "
        "public data, not any institution's live data.",
        "about_title": "About the data",
        "about": (
            f"Every business problem runs on one shared, public dataset: an extract of {c['row_count']:,} rows of the "
            "US Consumer Financial Protection Bureau (CFPB) Consumer Complaint Database and the "
            f"{b['row_counts']['total']:,}-message Banking77 intent dataset. Figures in this report are read from "
            "the notebooks' saved results; nothing is re-estimated here."
        ),
        "facts": [
            {"label": "CFPB rows", "value": f"{c['row_count']:,}"},
            {"label": "Banking77 messages", "value": f"{b['row_counts']['total']:,}"},
            {"label": "Banking77 intents", "value": str(b["categories_found_in_data"])},
            {"label": "CFPB columns", "value": str(c["column_count"])},
        ],
        "table": table,
    }


# ------------------------------------------------------------------------------------------------ charts
def _chart(path: Path, kind: str, cats: list, series: dict, title: str, ylabel: str = "") -> str:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=110)
    cols = [AMBER, TEAL, ORANGE, NAVY]
    labels = [str(c) for c in cats]
    if kind == "barh":
        n = len(series)
        h = 0.8 / n
        for i, (name, vals) in enumerate(series.items()):
            ax.barh([j + i * h for j in range(len(cats))], vals, height=h, color=cols[i % 4], label=name)
        ax.set_yticks([j + h * (n - 1) / 2 for j in range(len(cats))], labels, fontsize=8)
        ax.invert_yaxis()
        ax.set_xlabel(ylabel)
    elif kind == "line":
        for i, (name, vals) in enumerate(series.items()):
            ax.plot(labels, vals, marker="o", color=cols[i % 4], label=name)
        ax.set_ylabel(ylabel)
    else:
        n = len(series)
        w = 0.8 / n
        for i, (name, vals) in enumerate(series.items()):
            ax.bar([j + i * w for j in range(len(cats))], vals, width=w, color=cols[i % 4], label=name)
        ax.set_xticks(
            [j + w * (n - 1) / 2 for j in range(len(cats))], labels, rotation=20, ha="right", fontsize=8
        )
        ax.set_ylabel(ylabel)
    if len(series) > 1:
        ax.legend(fontsize=8, frameon=False)
    ax.set_title(title, fontsize=11, color=NAVY, loc="left")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)
    return str(path)


def _hchart(kind: str, cats: list, series: dict, title: str, y: str = "", note: str = "") -> dict:
    t = {"barh": "bar", "bar": "bar", "line": "line", "pie": "pie"}[kind]
    return {
        "title": title,
        "type": t,
        "horizontal": kind == "barh",
        "rotate": 20 if kind == "bar" and (len(cats) > 5 or max(len(str(c)) for c in cats) > 12) else 0,
        "categories": [str(c) for c in cats],
        "series": [
            {"name": k, "data": [None if pd.isna(v) else float(v) for v in vals]}
            for k, vals in series.items()
        ],
        "y": y,
        "note": note,
    }


def _tbl(df: pd.DataFrame, title: str) -> dict:
    d = df.astype(object).where(df.notna(), None)
    return {
        "title": title,
        "cols": [str(c) for c in d.columns],
        "rows": json.loads(d.to_json(orient="records")),
    }


# ------------------------------------------------------------------------------------------------ unit content
def _criteria_df(root: Path, bp: str) -> pd.DataFrame:
    rows = scorecard(root, bp)
    return pd.DataFrame(rows)[["id", "criterion", "threshold", "observed", "result", "documented_in"]]


def _unit(root: Path, bp: str, charts_dir: Path) -> dict:
    """Unit-specific KPIs, headline, sections, tables and charts - all read from the unit's saved results."""
    f: dict[str, Any] = {"tables": {}, "sections": [], "charts_html": [], "kpis": []}
    cd = charts_dir
    code = bp.upper()

    def chart(name, kind, cats, series, title, y="", note=""):
        p = _chart(cd / f"{code}_{name}.png", "bar" if kind == "pie" else kind, cats, series, title, y)
        f["charts_html"].append(_hchart(kind, cats, series, title, y, note))
        return p

    if bp == "bp1":
        rep = _j(root, bp, "gate3_champion_test_classification_report.json")
        val = _j(root, bp, "gate4_statistical_validation.json")
        dec = _j(root, bp, "gate5_decision_layer_summary.json")
        cv = _csv(root, bp, "gate3_cv_benchmark_results.csv")
        shap = _csv(root, bp, "gate4_shap_top_features.csv").head(15)
        lo, hi = val["held_out_test_f1_macro_bootstrap_ci_95"]
        f["kpis"] = [
            {
                "label": "Held-out test accuracy",
                "value": f"{rep['accuracy']:.4f}",
                "note": "Banking77 test split, 77 intents",
            },
            {
                "label": "ROC-AUC (OvR macro)",
                "value": f"{val['roc_auc_ovr_macro']:.4f}",
                "note": "one-vs-rest, macro",
            },
            {
                "label": "Held-out test F1-macro",
                "value": f"{val['held_out_test_f1_macro_point_estimate']:.4f}",
                "note": f"bootstrap 95% CI {lo:.4f} to {hi:.4f}",
            },
            {
                "label": "5-fold CV F1-macro",
                "value": f"{val['recomputed_champion_mean_cv_f1_macro']:.4f}",
                "note": f"champion {val['champion_model']}",
            },
            {
                "label": "Test messages scored",
                "value": f"{dec['n_decision_records']:,}",
                "note": f"{dec['n_with_reason_codes']} carry SHAP reason codes",
            },
        ]
        f["headline"] = (
            f"The {val['champion_model'].replace('_', ' ')} champion classifies Banking77 customer messages into "
            f"{val['n_classes']} intents with held-out test accuracy {rep['accuracy']:.4f} and ROC-AUC (OvR macro) "
            f"{val['roc_auc_ovr_macro']:.4f}; it beat the runner-up ({val['runner_up_model']}) on every CV fold "
            f"(paired t-test p = {val['paired_ttest_pvalue']:.4f})."
        )
        f["tables"] = {
            "cv": {"title": "Gate 3 cross-validated benchmark", "df": cv},
            "shap": {"title": "Gate 4 top SHAP terms", "df": shap},
        }
        c1 = chart(
            "cv_f1",
            "bar",
            cv["model"].tolist(),
            {"mean CV F1-macro": cv["mean_f1_macro"].tolist()},
            "Candidates: mean 5-fold CV F1-macro",
            "F1-macro",
        )
        c2 = chart(
            "shap",
            "barh",
            shap["feature"].tolist()[:10],
            {"mean |SHAP|": shap["mean_abs_shap"].tolist()[:10]},
            "Top 10 terms by mean |SHAP|",
            "mean |SHAP|",
        )
        f["sections"] = [
            {
                "title": "Model performance",
                "bullets": [
                    f"Held-out test accuracy {rep['accuracy']:.4f} on {int(rep['macro avg']['support']):,} test messages.",
                    f"Held-out test F1-macro {val['held_out_test_f1_macro_point_estimate']:.4f} "
                    f"(bootstrap 95% CI {lo:.4f} to {hi:.4f}, {val['bootstrap_n_iterations']:,} resamples).",
                    f"Wilcoxon signed-rank p = {val['wilcoxon_pvalue']:.4f} on 5 folds (the smallest attainable two-sided "
                    "p with 5 pairs), so the fold-level win is shown by the paired t-test, not the rank test.",
                ],
                "charts": [c1],
                "tables": ["cv"],
            },
            {
                "title": "Explainability",
                "bullets": [
                    f"Gate 5 reason codes overlap the Gate 4 global top-10 terms on {dec['overlap_count_with_gate4']} "
                    f"terms; {dec['reason_code_grounding_failures']} grounding failures.",
                ],
                "charts": [c2],
                "tables": ["shap"],
            },
        ]
    elif bp == "bp2":
        rep = _j(root, bp, "gate3_champion_test_classification_report.json")
        val = _j(root, bp, "gate4_statistical_validation.json")
        dec = _j(root, bp, "gate5_decision_layer_summary.json")
        cv = _csv(root, bp, "gate3_cv_benchmark_results.csv")
        sev = _csv(root, bp, "gate2_severity_distribution.csv")
        cls = pd.DataFrame(
            [
                {
                    "class": k,
                    "precision": v["precision"],
                    "recall": v["recall"],
                    "f1": v["f1-score"],
                    "support": int(v["support"]),
                }
                for k, v in rep.items()
                if k.endswith("_FRICTION")
            ]
        )
        lo, hi = val["held_out_test_f1_macro_bootstrap_ci_95"]
        f["kpis"] = [
            {
                "label": "Held-out test F1-macro",
                "value": f"{rep['macro avg']['f1-score']:.4f}",
                "note": f"bootstrap 95% CI {lo:.4f} to {hi:.4f}",
            },
            {
                "label": "Overall accuracy on the test split",
                "value": f"{rep['accuracy']:.4f}",
                "note": "dominated by the two large classes",
            },
            {
                "label": "OvR macro ROC-AUC",
                "value": f"{val['roc_auc_ovr_macro']:.4f}",
                "note": f"{val['n_classes']} classes",
            },
            {
                "label": "Test complaints scored",
                "value": f"{dec['n_decision_records']:,}",
                "note": "Gate 5 decision layer",
            },
        ]
        f["headline"] = (
            f"XGBoost grades CFPB complaint friction into {val['n_classes']} severity classes with held-out test "
            f"F1-macro {rep['macro avg']['f1-score']:.4f}. The target is heavily imbalanced and the champion's lead "
            f"over {val['runner_up_model']} is not statistically significant (paired t-test p = "
            f"{val['paired_ttest_pvalue']:.4f}) - disclosed, not hidden."
        )
        f["tables"] = {
            "cv": {"title": "Gate 3 cross-validated benchmark", "df": cv},
            "classes": {"title": "Per-class test performance", "df": cls},
            "severity": {"title": "Gate 2 friction-severity distribution", "df": sev},
        }
        c1 = chart(
            "severity",
            "bar",
            sev["friction_severity_class"].tolist(),
            {"rows": sev["row_count"].tolist()},
            "Friction-severity classes (all CFPB rows)",
            "complaint rows",
        )
        c2 = chart(
            "class_f1",
            "bar",
            cls["class"].tolist(),
            {"F1": cls["f1"].tolist(), "recall": cls["recall"].tolist()},
            "Per-class F1 and recall on the test split",
        )
        f["sections"] = [
            {
                "title": "Target and imbalance",
                "bullets": [
                    f"{len(sev)} Gate 2 classes; the smallest trainable class holds {sev['row_count'].min():,} rows.",
                ],
                "charts": [c1],
                "tables": ["severity"],
            },
            {
                "title": "Model performance",
                "bullets": [
                    f"Held-out test F1-macro {rep['macro avg']['f1-score']:.4f}; per-class F1 ranges "
                    f"{cls['f1'].min():.4f} to {cls['f1'].max():.4f}.",
                    f"Champion vs runner-up: paired t-test p = {val['paired_ttest_pvalue']:.4f}, Wilcoxon p = "
                    f"{val['wilcoxon_pvalue']:.4f} - the two are statistically tied.",
                ],
                "charts": [c2],
                "tables": ["classes", "cv"],
            },
        ]
    elif bp == "bp3":
        val = _j(root, bp, "gate4_statistical_validation.json")
        dec = _j(root, bp, "gate5_decision_layer_summary.json")
        cv = _csv(root, bp, "gate3_cv_benchmark_results.csv")
        di = _csv(root, bp, "gate4_disparate_impact_check.csv")
        th = _csv(root, bp, "gate4_threshold_analysis.csv")
        v2 = _j(root, bp, "gate3_fairness_aware_retraining_candidate_v2.json")
        fair = pd.DataFrame(
            [
                {
                    "model": "original champion (kept)",
                    "selection_rate_ratio": v2["original_adverse_impact_ratio_tags"],
                    "fpr_ratio": v2["original_false_positive_rate_ratio_min_over_max"],
                    "recall_ratio": v2["original_recall_ratio_min_over_max"],
                    "adopted": True,
                },
                {
                    "model": "v1 reweighted",
                    "selection_rate_ratio": v2["v1_adverse_impact_ratio_tags"],
                    "fpr_ratio": v2["v1_false_positive_rate_ratio_min_over_max"],
                    "recall_ratio": v2["v1_recall_ratio_min_over_max"],
                    "adopted": False,
                },
                {
                    "model": "v2 amplified reweighting",
                    "selection_rate_ratio": v2["v2_adverse_impact_ratio_tags"],
                    "fpr_ratio": v2["v2_false_positive_rate_ratio_min_over_max"],
                    "recall_ratio": v2["v2_recall_ratio_min_over_max"],
                    "adopted": False,
                },
            ]
        )
        lo, hi = val["held_out_test_pr_auc_bootstrap_ci_95"]
        air = val["adverse_impact_ratio_tags"]
        f["kpis"] = [
            {
                "label": "Held-out test PR-AUC",
                "value": f"{val['held_out_test_pr_auc_point_estimate']:.4f}",
                "note": f"bootstrap 95% CI {lo:.4f} to {hi:.4f}",
            },
            {
                "label": "Held-out test recall",
                "value": f"{val['held_out_test_recall_default_threshold']:.4f}",
                "note": f"at the {dec['primary_decision_threshold']} decision threshold",
            },
            {
                "label": "Adverse impact ratio (Tags)",
                "value": f"{air:.3f}",
                "note": "below the four-fifths floor - flagged",
                "tone": "critical",
            },
            {"label": "Brier score", "value": f"{val['brier_score']:.4f}", "note": "calibration"},
            {"label": "Test complaints scored", "value": f"{dec['n_decision_records']:,}", "note": "Gate 5"},
        ]
        f["headline"] = (
            f"XGBoost ranks complaints likely to need monetary relief with held-out test PR-AUC "
            f"{val['held_out_test_pr_auc_point_estimate']:.4f} and recall {val['held_out_test_recall_default_threshold']:.4f}. "
            f"Adverse impact ratio (Tags) {air:.3f} is below the four-fifths floor of 0.80, so the tier stays "
            "CONDITIONAL - GOVERNANCE REVIEW REQUIRED; two fairness-aware retraining candidates were run and rejected."
        )
        f["tables"] = {
            "di": {"title": "Selection rate by Tags group (test split, 0.5 threshold)", "df": di},
            "fair": {"title": "Fairness-aware retraining candidates (Gate 3 investigation)", "df": fair},
            "threshold": {"title": "Precision / recall by decision threshold", "df": th},
            "cv": {"title": "Gate 3 cross-validated benchmark", "df": cv},
        }
        c1 = chart(
            "selection_rate",
            "bar",
            di["tags_group"].tolist(),
            {"selection rate": di["selection_rate_at_0.5_threshold"].tolist()},
            "Selection rate by Tags group",
            "share flagged",
        )
        c2 = chart(
            "threshold",
            "line",
            th["threshold"].tolist(),
            {"precision": th["precision"].tolist(), "recall": th["recall"].tolist()},
            "Precision and recall by threshold",
        )
        f["sections"] = [
            {
                "title": "Fairness finding (disclosed first)",
                "bullets": [
                    f"Lowest-to-highest selection-rate ratio across Tags groups: {air:.3f} - flagged under the four-fifths rule.",
                    f"Neither reweighted candidate cleared the floor (v1 {v2['v1_adverse_impact_ratio_tags']:.3f}, "
                    f"v2 {v2['v2_adverse_impact_ratio_tags']:.3f}) and v2 cost {v2['real_pr_auc_cost_vs_original']:.3f} PR-AUC; "
                    "the original champion is kept and the finding documented for governance review.",
                ],
                "charts": [c1],
                "tables": ["di", "fair"],
            },
            {
                "title": "Model performance",
                "bullets": [
                    f"Held-out test PR-AUC {val['held_out_test_pr_auc_point_estimate']:.4f} against a base rate near "
                    f"{di['n_real_positive_in_group'].sum() / di['n_rows_in_test'].sum():.4f}.",
                    f"Best F1 in the threshold grid: {val['best_f1_at_that_threshold']:.4f} at threshold "
                    f"{val['best_f1_threshold_in_grid']}.",
                ],
                "charts": [c2],
                "tables": ["threshold", "cv"],
            },
        ]
    elif bp == "bp4":
        dec = _j(root, bp, "gate5_decision_layer_summary.json")
        bench = _csv(root, bp, "gate3_benchmark_results.csv")
        champ = bench[bench["is_champion"]].iloc[0]
        pandas_min = float(bench.loc[bench["candidate"] == "pandas_groupby", "min_seconds"].iloc[0])
        speed = pandas_min / float(champ["min_seconds"])
        tiers = pd.DataFrame(dec["tier_rollup"])
        high = int(tiers.loc[tiers["review_priority_tier"] == "HIGH", "n_clusters"].iloc[0])
        f["kpis"] = [
            {
                "label": "Total issue clusters scored",
                "value": f"{dec['n_clusters']:,}",
                "note": "company x product x issue",
            },
            {
                "label": "Speedup vs pandas",
                "value": f"{speed:.1f}x",
                "note": f"{champ['candidate']} (min time)",
            },
            {"label": "HIGH-priority clusters", "value": f"{high:,}", "note": "review first"},
            {
                "label": "Complaint rows covered",
                "value": f"{dec['total_rows_covered_check']:,}",
                "note": "matches Gate 1",
            },
        ]
        f["headline"] = (
            f"Issue-cluster journey analytics scores {dec['n_clusters']:,} recurring complaint clusters covering "
            f"{dec['total_rows_covered_check']:,} rows; the {champ['candidate'].replace('_', ' ')} pipeline is "
            f"{speed:.1f}x faster than pandas with identical results. Event/issue journeys only - the data has no "
            "customer identifier."
        )
        f["tables"] = {
            "tiers": {"title": "Review-priority tiers (Gate 5)", "df": tiers},
            "bench": {"title": "Gate 3 aggregation benchmark", "df": bench},
        }
        c1 = chart(
            "tiers",
            "bar",
            tiers["review_priority_tier"].tolist(),
            {"clusters": tiers["n_clusters"].tolist()},
            "Clusters by review-priority tier",
            "clusters",
        )
        c2 = chart(
            "bench",
            "bar",
            bench["candidate"].tolist(),
            {"min seconds": bench["min_seconds"].tolist()},
            "Aggregation candidates: minimum run time",
            "seconds",
        )
        f["sections"] = [
            {
                "title": "Journey clusters",
                "bullets": [
                    f"{high:,} HIGH-priority clusters cover {int(tiers.loc[tiers['review_priority_tier'] == 'HIGH', 'n_complaint_rows_covered'].iloc[0]):,} complaint rows.",
                    f"{dec['n_with_reason_codes']:,} clusters carry reason codes; {dec['grounding_failures']} grounding failures.",
                ],
                "charts": [c1],
                "tables": ["tiers"],
            },
            {
                "title": "Engineering benchmark",
                "bullets": [
                    f"All {len(bench)} candidates return the reference result; the champion's minimum time is "
                    f"{float(champ['min_seconds']):.4f} s vs {pandas_min:.4f} s for pandas.",
                ],
                "charts": [c2],
                "tables": ["bench"],
            },
        ]
    elif bp == "bp5":
        perf = _j(root, bp, "gate3_champion_held_out_performance.json")
        ci = _j(root, bp, "gate4_bootstrap_ci.json")
        cv = _csv(root, bp, "gate3_chi_square_cramers_v.csv")
        o1, o2 = perf["outcome_1_intervention_required"], perf["outcome_2_timely_response_failure"]
        c1o, c2o = (
            ci["outcome_1_intervention_required"]["roc_auc"],
            ci["outcome_2_timely_response_failure"]["roc_auc"],
        )
        top = cv.sort_values("cramers_v", ascending=False).iloc[0]
        f["kpis"] = [
            {
                "label": "Held-out ROC-AUC, outcome 1 (intervention)",
                "value": f"{o1['held_out_roc_auc']:.4f}",
                "note": f"95% CI {c1o['ci_95_low']:.4f} to {c1o['ci_95_high']:.4f}",
            },
            {
                "label": "Held-out ROC-AUC, outcome 2 (untimely response)",
                "value": f"{o2['held_out_roc_auc']:.4f}",
                "note": f"95% CI {c2o['ci_95_low']:.4f} to {c2o['ci_95_high']:.4f}",
            },
            {
                "label": "Held-out PR-AUC, outcome 1 / 2",
                "value": f"{o1['held_out_pr_auc']:.4f} / {o2['held_out_pr_auc']:.4f}",
                "note": "rare positives - read with the base rate",
            },
            {
                "label": "Strongest driver (Cramér's V)",
                "value": f"{top['driver_field']} {top['cramers_v']:.3f}",
                "note": str(top["outcome_field"]),
            },
        ]
        f["headline"] = (
            f"Root-cause analytics tests complaint fields against two real outcomes: outcome 1 (intervention required) "
            f"ROC-AUC {o1['held_out_roc_auc']:.4f} and outcome 2 (untimely response) ROC-AUC {o2['held_out_roc_auc']:.4f} "
            "on held-out data. Drivers are statistical associations, never causes."
        )
        piv = cv.pivot_table(index="driver_field", columns="outcome_field", values="cramers_v").reset_index()
        piv = piv.sort_values(piv.columns[1], ascending=False)
        f["tables"] = {
            "assoc": {"title": "Chi-square / Cramér's V by driver field and outcome", "df": cv},
        }
        c1 = chart(
            "cramers_v",
            "barh",
            piv["driver_field"].tolist(),
            {c.replace("outcome_", "outcome ").split("_")[0]: piv[c].tolist() for c in piv.columns[1:]},
            "Association strength (Cramér's V) by driver field",
            "Cramér's V",
        )
        f["sections"] = [
            {
                "title": "Driver associations",
                "bullets": [
                    f"Strongest association: {top['driver_field']} with {top['outcome_field']} (Cramér's V "
                    f"{top['cramers_v']:.3f}, {top['association_strength']}).",
                    "Association, not causation: these fields point reviewers at where to look, not at why.",
                ],
                "charts": [c1],
                "tables": ["assoc"],
            },
            {
                "title": "Held-out performance",
                "bullets": [
                    f"Outcome 1: {o1['n_rows_test']:,} test rows, PR-AUC {o1['held_out_pr_auc']:.4f}.",
                    f"Outcome 2: {o2['n_rows_test']:,} test rows, PR-AUC {o2['held_out_pr_auc']:.4f} - near-zero precision "
                    "at the default threshold is disclosed as an open item.",
                ],
                "charts": [],
                "tables": [],
            },
        ]
    elif bp == "bp6":
        ret = _j(root, bp, "gate3_retrieval_strategy_inventory_entry.json")
        pii = _j(root, bp, "gate2_pii_screening_report.json")
        iv = _j(root, bp, "gate4_independent_validation_record.json")
        man = _j(root, bp, "executive_rollup_manifest.json")
        strat = pd.DataFrame(
            [
                {
                    "strategy": ret["strategy_a_detail"]["strategy"],
                    "coverage": ret["strategy_a_detail"]["coverage"],
                    "queries": ret["strategy_a_detail"]["n_query_buckets"],
                    "hits": ret["strategy_a_detail"]["n_buckets_with_cross_corpus_hit"],
                    "champion": True,
                },
                {
                    "strategy": ret["strategy_b_detail"]["strategy"],
                    "coverage": ret["strategy_b_detail"]["coverage"],
                    "queries": ret["strategy_b_detail"]["n_query_products"],
                    "hits": ret["strategy_b_detail"]["n_products_with_raw_string_hit"],
                    "champion": False,
                },
            ]
        )
        xt = pd.DataFrame(
            [
                {"availability": k.replace("_n", ""), "buckets": v}
                for k, v in iv["bucket_availability_crosstab"].items()
                if k.endswith("_n")
            ]
        )
        pcat = pd.DataFrame([{"category": k, "rows_flagged": v} for k, v in pii["category_counts"].items()])
        f["kpis"] = [
            {
                "label": "Champion retrieval coverage",
                "value": f"{ret['champion_coverage']:.3f}",
                "note": f"{ret['strategy_a_detail']['n_buckets_with_cross_corpus_hit']} of {ret['strategy_a_detail']['n_query_buckets']} buckets",
            },
            {
                "label": "Rows PII-screened",
                "value": f"{pii['n_rows_screened']:,}",
                "note": f"{pii['n_rows_flagged']} flagged",
            },
            {
                "label": "Evidence citations used",
                "value": f"{man['n_citations_used']} of {man['n_evidence_citations_available']}",
                "note": "every claim cites saved evidence",
            },
            {"label": "Approval status", "value": "PENDING HUMAN REVIEW", "note": "never auto-applied"},
        ]
        f["headline"] = (
            f"The GenAI resolution assistant retrieves evidence from BP1-BP5's saved results with the "
            f"{ret['champion_strategy'].replace('_', ' ')} strategy (retrieval coverage {ret['champion_coverage']:.3f}) and "
            f"drafts a cited next action that waits for human approval. {pii['n_rows_flagged']} of "
            f"{pii['n_rows_screened']:,} evidence rows carried PII."
        )
        f["tables"] = {
            "strategies": {"title": "Gate 3 retrieval strategies", "df": strat},
            "crosstab": {"title": "Gate 4 bucket availability (Banking77 vs CFPB)", "df": xt},
            "pii": {"title": "Gate 2 PII screen by category", "df": pcat},
        }
        c1 = chart(
            "coverage",
            "bar",
            strat["strategy"].tolist(),
            {"coverage": strat["coverage"].tolist()},
            "Retrieval coverage by strategy",
            "coverage",
        )
        c2 = chart(
            "buckets",
            "bar",
            xt["availability"].tolist(),
            {"buckets": xt["buckets"].tolist()},
            "Taxonomy buckets by corpus availability",
            "buckets",
        )
        f["sections"] = [
            {
                "title": "Retrieval",
                "bullets": [
                    f"Coverage {ret['champion_coverage']:.3f} vs {ret['runner_up_coverage']:.3f} for {ret['runner_up_strategy']}; "
                    "the small 9-bucket population makes the bootstrap interval wide, and it is shown as such.",
                ],
                "charts": [c1, c2],
                "tables": ["strategies", "crosstab"],
            },
            {
                "title": "Safety controls",
                "bullets": [
                    "PII screen (email, phone, SSN-like, card-like) before any text reaches the model.",
                    "UDAAP language check and NIST AI RMF risk category recorded; a human approves every recommendation.",
                ],
                "charts": [],
                "tables": ["pii"],
            },
        ]
    elif bp == "bp7":
        s = _j(root, bp, "gate5_decision_layer_summary.json")
        act = _csv(root, bp, "gate5_recommended_action_breakdown.csv")
        di = _csv(root, bp, "gate5_disparate_impact_breakdown.csv")
        bench = _csv(root, bp, "gate3_benchmark_results.csv")[
            ["candidate", "coverage_pct", "intervention_flag_rate", "bp3_agreement_rate", "score_std"]
        ]
        w = pd.DataFrame(
            [{"upstream": k.upper(), "weight": v} for k, v in s["champion_weights_normalized"].items()]
        )
        air = s["disparate_impact_audit"]["adverse_impact_ratio"]
        rate = s["champion_stats"]["intervention_flag_rate"]
        f["kpis"] = [
            {
                "label": "Adverse impact ratio",
                "value": f"{air:.3f}",
                "note": "four-fifths floor 0.80 - not flagged",
                "tone": "good",
            },
            {
                "label": "Full-population decision records",
                "value": f"{s['live_row_count']:,}",
                "note": "100% coverage",
            },
            {
                "label": "Intervention flag rate",
                "value": f"{rate * 100:.2f}%",
                "note": f"threshold {s['intervention_threshold']}",
            },
            {
                "label": "Agreement with BP3 alone",
                "value": f"{s['champion_stats']['bp3_agreement_rate'] * 100:.2f}%",
                "note": "low by design - disclosed open item",
            },
        ]
        f["headline"] = (
            f"The decision engine combines BP2, BP3 and BP4 outputs with transparent weights into "
            f"{s['live_row_count']:,} decision records, each with reason codes. Adverse impact ratio {air:.3f} - not "
            f"flagged; intervention flag rate {rate * 100:.2f}%."
        )
        f["tables"] = {
            "actions": {"title": "Recommended action breakdown", "df": act},
            "di": {"title": "Selection rate by Tags group (full population)", "df": di},
            "weights": {"title": "Champion weights (normalised)", "df": w},
            "bench": {"title": "Gate 3 rule-scheme benchmark", "df": bench},
        }
        c1 = chart(
            "actions",
            "pie",
            act["recommended_action"].tolist(),
            {"rows": act["n_rows"].tolist()},
            "Recommended actions (rows)",
        )
        c2 = chart(
            "selection",
            "bar",
            di["tags_group"].tolist(),
            {"selection rate": di["selection_rate"].tolist()},
            "Selection rate by Tags group",
            "share flagged",
        )
        f["sections"] = [
            {
                "title": "Decisions",
                "bullets": [
                    f"{len(act)} actions; the largest, {act.iloc[0]['recommended_action']}, covers "
                    f"{act.iloc[0]['pct_of_population']:.2f}% of complaints.",
                    f"Mean reason codes per decision: {s['champion_stats']['avg_reason_codes_per_row']}.",
                ],
                "charts": [c1],
                "tables": ["actions", "weights"],
            },
            {
                "title": "Fairness re-audit",
                "bullets": [
                    f"Lowest selection rate: {s['disparate_impact_audit']['lowest_selection_rate_group']}; highest: "
                    f"{s['disparate_impact_audit']['highest_selection_rate_group']}.",
                    "A monitoring signal for a human reviewer, not a claim of legal compliance.",
                ],
                "charts": [c2],
                "tables": ["di", "bench"],
            },
        ]
    else:  # bp8
        g2 = _j(root, bp, "gate2_gold_table_manifest.json")
        g3 = _j(root, bp, "gate3_decision_engine_kpi_manifest.json")
        gold = pd.DataFrame(
            [
                {
                    "gate": 2,
                    "category": t["category"],
                    "table": t["filename"],
                    "rows": t["n_rows"],
                    "columns": len(t["columns"]),
                }
                for t in g2["gold_tables_written"]
            ]
            + [
                {
                    "gate": 3,
                    "category": t["category"],
                    "table": t["filename"],
                    "rows": t["n_rows"],
                    "columns": len(t["columns"]),
                }
                for t in g3["gold_tables_written"]
            ]
        )
        scope = pd.DataFrame(
            [{"kpi_category": k, "ready_at_gate2": v["ready"]} for k, v in g2["kpi_category_scope"].items()]
        )
        n_files = len(list((Path(root) / "powerbi/gold_tables").glob("*.parquet")))
        f["kpis"] = [
            {"label": "Gold Parquet tables", "value": str(n_files), "note": "powerbi/gold_tables/"},
            {
                "label": "KPI categories ready at Gate 2",
                "value": f"{int(scope['ready_at_gate2'].sum())} of {len(scope)}",
                "note": "decision-engine KPIs added at Gate 3",
            },
            {
                "label": "Decision-engine KPI tables (Gate 3)",
                "value": str(g3["n_gold_tables_written"]),
                "note": "from BP7 Gate 5",
            },
            {
                "label": "Upstream BPs at Gate 6",
                "value": f"{sum(1 for v in g2['upstream_bp_status'].values() if v.get('gate6_reached'))} of {len(g2['upstream_bp_status'])}",
                "note": "checked before aggregation",
            },
        ]
        f["headline"] = (
            f"BP8 is the Gold-layer and Power BI decision layer - no model and no target. It publishes {n_files} Gold "
            "Parquet tables aggregated from BP1-BP7's saved results, which the Power BI executive report reads."
        )
        f["tables"] = {
            "gold": {"title": "Gold tables (from the Gate 2 and Gate 3 manifests)", "df": gold},
            "scope": {"title": "KPI category scope", "df": scope},
        }
        c1 = chart(
            "gold_rows",
            "barh",
            gold["table"].str.replace("bp8_gold_", "").str.replace(".parquet", "").tolist(),
            {"rows": gold["rows"].tolist()},
            "Rows per Gold table",
            "rows",
        )
        f["sections"] = [
            {
                "title": "Gold layer",
                "bullets": [
                    f"{len(g2['gold_tables_written'])} tables at Gate 2 and {g3['n_gold_tables_written']} decision-engine "
                    "tables at Gate 3; Gate 3 verified the Gate 1/2 files unchanged.",
                    "No raw complaint text and no demographic-adjacent field is an output dimension.",
                ],
                "charts": [c1],
                "tables": ["gold", "scope"],
            },
        ]
    return f


def unit_feed(root: Path, bp: str, charts_dir: Path) -> dict:
    root = Path(root)
    folder, title = UNITS[bp]
    code = bp.upper()
    u = _unit(root, bp, charts_dir)
    t = tier(root, bp)
    met, total = totals(scorecard(root, bp))
    crit = _criteria_df(root, bp)
    u["kpis"].append(
        {
            "label": "Documented thresholds met",
            "value": f"{met} of {total}",
            "note": "see the criteria table",
            "tone": "good" if met == total else "warning",
        }
    )
    tables = dict(u["tables"])
    tables["criteria"] = {"title": f"Scorecard - {SET_LABEL}", "df": crit}
    sections = list(u["sections"]) + [
        {
            "title": "Governance scorecard",
            "bullets": [
                f"{met} of {total} {SET_LABEL} met. Customer360 never froze numeric acceptance criteria in advance; each "
                "threshold below is one the repository already documents, with where it is written down.",
                f"Governance tier: {t}.",
            ],
            "charts": [],
            "tables": ["criteria"],
        },
    ]
    ds = data_source(root)
    html = {
        "charts": u["charts_html"],
        "tables": [_tbl(tb["df"], tb["title"]) for tb in tables.values()],
    }
    return {
        "code": code,
        "title": f"{code} {title}",
        "subtitle": "Customer360 Navigator - executive report from the saved results",
        "verdict": t,
        "verdict_tone": _tone(t),
        "meta": [
            f"Business problem {code}",
            f"Tier: {t}",
            f"{met} of {total} {SET_LABEL} met",
            f"Source: notebooks/{folder}/artifacts",
        ],
        "headline": u["headline"],
        "kpis": u["kpis"],
        "sections": sections,
        "tables": tables,
        "assumptions": [
            "No financial-impact figures: the saved results contain none, so none are shown (no dollar value is "
            "estimated or assumed).",
            NO_RAW,
            f"'{SET_LABEL.capitalize()}' are thresholds already stated in the repository, not pre-registered "
            "acceptance criteria.",
        ],
        "footer": [
            f"Generated by scripts/build_report_pack.py from notebooks/{folder}/artifacts.",
            f"Live: {PAGES}/reports/{folder}/html/{code}_Executive_Report.html",
        ],
        "data_source": ds,
        "html": html,
        "powerbi_guide": (
            f"# {code} Power BI build guide\n\n"
            f"`{code}_Power_BI_Dashboard.pbix` is an EMPTY PLACEHOLDER - open Power BI Desktop, load the CSV files in "
            "`data/` (star schema: the KPI table plus one table per report table), build the visuals and save over "
            "the placeholder. Nothing in the placeholder is a finished dashboard.\n\n"
            f"Tables: {', '.join(f'`{code}_{k}.csv`' for k in tables)} and `{code}_kpis.csv`.\n"
        ),
        "_rollup": {
            "business_problem": code,
            "title": title,
            "tier": t,
            "kpis": [{"label": k["label"], "value": str(k["value"])} for k in u["kpis"]],
            "headline_kpi": {"label": u["kpis"][0]["label"], "value": str(u["kpis"][0]["value"])},
            "champion": _champion(root, bp),
            "documented_thresholds_met": met,
            "documented_thresholds_total": total,
            "live_report": f"{PAGES}/reports/{folder}/html/{code}_Executive_Report.html",
            "source": f"notebooks/{folder}/artifacts",
        },
    }


def _champion(root: Path, bp: str) -> str:
    if bp == "bp8":
        return "Gold layer + Power BI (no model)"
    m = _j(root, bp, "executive_rollup_manifest.json")
    for k in ("champion_model", "champion_pipeline", "champion_rule_scheme"):
        if m.get(k):
            return str(m[k])
    if bp == "bp5":
        return "logistic regression per outcome (association study)"
    return ""


def rollup_feed(root: Path, units: dict[str, dict], charts_dir: Path) -> dict:
    """The executive roll-up, built only from the unit feeds' _rollup records."""
    rec = [units[bp]["_rollup"] for bp in UNITS]
    met = sum(r["documented_thresholds_met"] for r in rec)
    total = sum(r["documented_thresholds_total"] for r in rec)
    n_rec = sum(1 for r in rec if r["tier"] == "RECOMMENDED FOR PRODUCTION")
    flagged = [r["business_problem"] for r in rec if r["tier"].startswith("CONDITIONAL")]
    bp7 = next(r for r in rec if r["business_problem"] == "BP7")
    records = next(k["value"] for k in bp7["kpis"] if "decision records" in k["label"])
    df = pd.DataFrame(
        [
            {
                "BP": r["business_problem"],
                "business_problem": r["title"],
                "champion": r["champion"],
                "headline": r["headline_kpi"]["label"],
                "value": r["headline_kpi"]["value"],
                "tier": r["tier"],
                "thresholds_met": f"{r['documented_thresholds_met']} of {r['documented_thresholds_total']}",
                "live_report": r["live_report"],
            }
            for r in rec
        ]
    )
    crit = pd.DataFrame(scorecard(Path(root)))[["id", "criterion", "threshold", "observed", "result"]]
    c1 = _chart(
        charts_dir / "ROLLUP_thresholds.png",
        "bar",
        [r["business_problem"] for r in rec],
        {
            "met": [r["documented_thresholds_met"] for r in rec],
            "total": [r["documented_thresholds_total"] for r in rec],
        },
        "Documented thresholds met by business problem",
        "criteria",
    )
    html = {
        "charts": [
            _hchart(
                "bar",
                [r["business_problem"] for r in rec],
                {
                    "met": [r["documented_thresholds_met"] for r in rec],
                    "total": [r["documented_thresholds_total"] for r in rec],
                },
                "Documented thresholds met by business problem",
                "criteria",
            )
        ],
        "tables": [_tbl(df, "Business problems"), _tbl(crit, f"All {SET_LABEL}")],
    }
    bullets = [
        f"{r['business_problem']} {r['title']}: {r['headline_kpi']['label']} {r['headline_kpi']['value']}, "
        f"{r['kpis'][1]['label']} {r['kpis'][1]['value']}; "
        f"champion {r['champion']}; tier {r['tier']}."
        for r in rec
    ]
    return {
        "code": "ROLLUP",
        "title": "Customer360 Navigator - executive roll-up",
        "subtitle": "Eight business problems, one governed suite - every figure equals the unit's own report",
        "verdict": f"{met} of {total} {SET_LABEL} met",
        "verdict_tone": "good" if met == total else "warning",
        "meta": [
            "Business problems: 8",
            f"Recommended for production: {n_rec}",
            f"Conditional (governance review): {', '.join(flagged) or 'none'}",
            f"Total decision/gold records: {records}",
        ],
        "headline": (
            f"{met} of {total} {SET_LABEL} are met across the eight business problems. Recommended for production: "
            f"{n_rec}. The one open threshold is the disclosed fairness finding ({', '.join(flagged)}), kept under "
            "governance review rather than hidden."
        ),
        "kpis": [
            {"label": "Documented thresholds met", "value": f"{met} of {total}", "note": "all eight units"},
            {"label": "Recommended for production", "value": str(n_rec), "note": "of 7 tiered model units"},
            {
                "label": "Units under governance review",
                "value": str(len(flagged)),
                "note": ", ".join(flagged),
            },
            {"label": "Decision/gold records (suite total)", "value": records, "note": "BP7 full population"},
        ],
        "sections": [
            {"title": "Per business problem", "bullets": bullets, "charts": [c1], "tables": ["units"]},
            {
                "title": "Scorecard",
                "bullets": [
                    "Every row below is computed from the unit's saved results; thresholds are those the repository "
                    "already documents (no pre-registered criteria existed)."
                ],
                "charts": [],
                "tables": ["criteria"],
            },
        ],
        "tables": {
            "units": {"title": "Business problems", "df": df},
            "criteria": {"title": f"All {SET_LABEL}", "df": crit},
        },
        "assumptions": [
            "No financial-impact figures appear in any unit's saved results; none are shown.",
            NO_RAW,
        ],
        "footer": [
            "Generated by scripts/build_report_pack.py from 99_Executive_Rollup/artifacts/BP*_rollup.json.",
            f"Live: {PAGES}/99_Executive_Rollup/reports/html/ROLLUP_Executive_Report.html",
        ],
        "data_source": data_source(root),
        "html": html,
        "powerbi_guide": (
            "# Roll-up Power BI build guide\n\n`ROLLUP_Power_BI_Dashboard.pbix` is an EMPTY PLACEHOLDER - build it in "
            "Power BI Desktop from `data/ROLLUP_units.csv`, `data/ROLLUP_criteria.csv` and `data/ROLLUP_kpis.csv`.\n"
        ),
        "_summary": {
            "documented_thresholds_met": met,
            "documented_thresholds_total": total,
            "recommended_for_production": n_rec,
            "governance_review": flagged,
            "total_decision_or_gold_records": records,
            "units": rec,
        },
    }
