"""Build the governance pack (governance/) and the platform config (config/) from what the repository contains.

Every row comes from a committed, saved result (notebooks/**/artifacts, configs/, CHANGELOG.md, requirements.txt,
powerbi/gold_tables/). Nothing that would need the raw data or the laptop environment is invented: such files say
"pending laptop run" and name the step that would produce them.

    python scripts/build_governance.py           # write governance/*.csv|json and config/*.json
    python scripts/build_governance.py --check   # CI: fail if any of them is out of date
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from reporting.c360_criteria import UNITS, artifact, scorecard, totals  # noqa: E402

GOV, CFG = ROOT / "governance", ROOT / "config"
PROFILE = ROOT / "notebooks/01_data_acquisition_profiling/artifacts/data_profile_summary.json"


def _j(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _a(bp: str, name: str) -> Any:
    return _j(artifact(ROOT, bp, name))


def _csv_text(header: list[str], rows: list[list[Any]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def _dump(obj: Any) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


# ------------------------------------------------------------------------------------------------ config/
def data_contract(p: dict) -> dict:
    c, b = p["cfpb"], p["banking77"]
    notes = {
        "Complaint ID": "key - 1:1 with rows (BP4 policy unit_1_complaint_event_journey)",
        "Tags": "demographic-adjacent - used only for disparate-impact audits (BP3, BP7), never a model feature "
        "or a BP8 output dimension",
        "ZIP code": "never a BP8 output dimension (BP8 scope_boundaries)",
        "Company response to consumer": "BP3/BP5 outcome 1 source field",
        "Timely response?": "BP2 friction signal / BP5 outcome 2 source field",
        "Date received": f"string M/D/YYYY, observed {c['date_received_range_str']['min_date_received_str']} to "
        f"{c['date_received_range_str']['max_date_received_str']}",
    }
    return {
        "source": "notebooks/01_data_acquisition_profiling/artifacts/data_profile_summary.json",
        "note": "Observed facts from the profiling notebook; the raw files are not committed (data/ is gitignored).",
        "datasets": {
            "cfpb_complaints": {
                "file": "data/raw/cfpb_complaints.csv",
                "rows": c["row_count"],
                "columns": [
                    {
                        "name": col,
                        "observed_nulls": c["null_counts"][col],
                        "observed_distinct": c["distinct_counts"][col],
                        "nullable": c["null_counts"][col] > 0,
                        **({"note": notes[col]} if col in notes else {}),
                    }
                    for col in c["columns"]
                ],
            },
            "banking77": {
                "files": ["data/external/banking77_train.csv", "data/external/banking77_test.csv"],
                "rows": b["row_counts"],
                "columns": [
                    {
                        "name": "text",
                        "observed_nulls": b["null_counts"]["text"],
                        "nullable": False,
                        "observed_length_chars": [
                            b["text_length_stats_chars"]["min_chars"],
                            b["text_length_stats_chars"]["max_chars"],
                        ],
                    },
                    {
                        "name": "category",
                        "observed_nulls": b["null_counts"]["category"],
                        "nullable": False,
                        "allowed_values": f"{b['categories_expected']} intents (banking77_categories.json)",
                    },
                ],
            },
        },
    }


def dq_rules() -> list[dict]:
    prof = "notebooks/01_data_acquisition_profiling (data_profile_summary.json)"
    return [
        {
            "id": "CFPB-ROWS",
            "dataset": "cfpb",
            "rule": "row count equals the profiled extract",
            "expect": 1048575,
            "documented_in": "BP4 Gate 5 total_rows_covered_matches_gate1",
        },
        {
            "id": "CFPB-ID-UNIQUE",
            "dataset": "cfpb",
            "rule": "Complaint ID has no duplicate groups",
            "expect": 0,
            "documented_in": "BP4 policy.json (Complaint ID 1:1 with rows)",
        },
        *[
            {
                "id": f"CFPB-NOTNULL-{i}",
                "dataset": "cfpb",
                "column": col,
                "rule": "no nulls",
                "expect": 0,
                "documented_in": prof,
            }
            for i, col in enumerate(
                [
                    "Complaint ID",
                    "Date received",
                    "Date sent to company",
                    "Product",
                    "Issue",
                    "Company",
                    "Timely response?",
                ],
                1,
            )
        ],
        {
            "id": "CFPB-RESP-NULL",
            "dataset": "cfpb",
            "column": "Company response to consumer",
            "rule": "null outcome rows equal the documented exclusion count",
            "expect": 2,
            "documented_in": "BP3 policy.json exclusion_reasons (2 rows)",
        },
        {
            "id": "B77-CATS",
            "dataset": "banking77",
            "rule": "every expected intent is present",
            "expect": 77,
            "documented_in": prof,
        },
        {
            "id": "B77-NOTNULL",
            "dataset": "banking77",
            "rule": "no nulls in text or category",
            "expect": 0,
            "documented_in": prof,
        },
        {
            "id": "B77-DUP",
            "dataset": "banking77",
            "rule": "no duplicate text rows",
            "expect": 0,
            "documented_in": prof,
        },
        {
            "id": "B77-OVERLAP",
            "dataset": "banking77",
            "rule": "train/test exact-text overlap",
            "expect": 0,
            "documented_in": "BP1 policy.json leakage_rules (must be 0)",
        },
    ]


def dq_observed(rule: dict, p: dict) -> Any:
    c, b = p["cfpb"], p["banking77"]
    rid = rule["id"]
    if rid == "CFPB-ROWS":
        return c["row_count"]
    if rid == "CFPB-ID-UNIQUE":
        return c["duplicate_complaint_id_groups"]
    if rid.startswith("CFPB-NOTNULL") or rid == "CFPB-RESP-NULL":
        return c["null_counts"][rule["column"]]
    if rid == "B77-CATS":
        return b["categories_found_in_data"]
    if rid == "B77-NOTNULL":
        return b["null_counts"]["text"] + b["null_counts"]["category"]
    if rid == "B77-DUP":
        return b["duplicate_text_rows"]
    if rid == "B77-OVERLAP":
        return _a("bp1", "policy.json")["live_checks"]["train_test_exact_text_overlap_rows"]
    raise KeyError(rid)


def pipeline_config() -> dict:
    units = {}
    for bp, (folder, title) in UNITS.items():
        nbs = sorted(p.name for p in (ROOT / "notebooks" / folder).glob("*.ipynb") if "BACKUP" not in p.name)
        units[bp.upper()] = {
            "title": title,
            "notebooks": f"notebooks/{folder}/",
            "gate_notebooks": nbs,
            "saved_results": f"notebooks/{folder}/artifacts/",
            "unit_config": f"configs/{folder}.yaml",
            "unit_criteria": f"config/business_problems/{bp}_criteria.json",
            "models": f"models/{folder}/",
            "reports": f"reports/{folder}/",
        }
    return {
        "suite": "Customer360 Navigator",
        "order": ["01_data_acquisition_profiling"] + [b.upper() for b in UNITS] + ["99_Executive_Rollup"],
        "runtime": {
            "limits": "configs/resource_limits.yaml",
            "notebook_runtime": "src/runtime/nb_runtime.py",
        },
        "orchestration": "orchestration/pipeline_flow.py (Prefect)",
        "reporting": {
            "pack": "scripts/build_report_pack.py",
            "governance": "scripts/build_governance.py",
            "consistency": "scripts/check_report_consistency.py",
            "site": "scripts/build_site.py",
        },
        "units": units,
    }


# ------------------------------------------------------------------------------------------------ governance/
def model_inventory() -> dict:
    out = []
    for bp, (folder, title) in UNITS.items():
        e: dict[str, Any] = {"unit": bp.upper(), "title": title}
        inv = artifact(ROOT, bp, "model_inventory_entry.json")
        if inv.exists():
            d = _j(inv)
            e.update(
                {
                    k: d[k]
                    for k in (
                        "model_name",
                        "model_family",
                        "target_variable",
                        "n_train_rows",
                        "n_test_rows",
                        "generated_at_utc",
                    )
                    if k in d
                }
            )
        elif bp == "bp6":
            d = _a(bp, "gate3_retrieval_strategy_inventory_entry.json")
            e.update(
                {
                    "model_name": d["champion_strategy"],
                    "model_family": "retrieval strategy + GenAI drafting " "(human approval required)",
                    "generated_at_utc": d["generated_at_utc"],
                }
            )
        elif bp == "bp8":
            e.update({"model_name": None, "model_family": "Gold-layer aggregation (no model)"})
        else:
            m = _a(bp, "executive_rollup_manifest.json")
            e["model_name"] = (
                m.get("champion_pipeline")
                or m.get("champion_rule_scheme")
                or ("logistic regression (one per outcome)" if bp == "bp5" else None)
            )
        # Only what the repository tracks: the trained files are gitignored, and the metadata files a checkout may
        # hold are CI fixtures written by scripts/make_ci_fixtures.py, so local files are never read here.
        e["committed_model_file"] = (
            "none - trained bundle gitignored; CI writes labelled synthetic fixtures (scripts/make_ci_fixtures.py, "
            "ADR 0007)"
            if bp in ("bp1", "bp2", "bp3", "bp4")
            else (
                "none - the service reads the committed saved results"
                if bp in ("bp5", "bp6", "bp7")
                else "none"
            )
        )
        e["tier"] = __import__("reporting.c360_feeds", fromlist=["tier"]).tier(ROOT, bp)
        met, total = totals(scorecard(ROOT, bp))
        e["documented_thresholds"] = f"{met} of {total}"
        out.append(e)
    return {"generated_from": "notebooks/*/artifacts + models/*/*_metadata.json", "models": out}


def findings() -> list[list[Any]]:
    g = {bp: _a(bp, "gate6_governance_summary.json") for bp in UNITS if bp != "bp8"}
    v2 = _a("bp2", "gate4_statistical_validation.json")
    a = lambda bp, n: f"notebooks/{UNITS[bp][0]}/artifacts/{n}"  # noqa: E731
    rows = [
        [
            "F-01",
            "BP3",
            "High",
            f"Adverse impact ratio (Tags) {g['bp3']['adverse_impact_ratio_tags_carried_forward']} "
            "below the four-fifths floor",
            a("bp3", "gate6_governance_summary.json"),
            "Accepted and disclosed; tier CONDITIONAL - governance review (configs/bp3 governance decision)",
        ],
        [
            "F-02",
            "BP3",
            "Low",
            f"{g['bp3']['n_gate3_near_zero_recall_anomalies_detected']} Gate 3 candidates with "
            "near-zero recall",
            a("bp3", "gate6_governance_summary.json"),
            "Informational - candidates not selected",
        ],
        [
            "F-03",
            "BP1",
            "Low",
            f"{g['bp1']['n_gate3_near_random_anomalies_detected']} near-random and "
            f"{g['bp1']['n_gate3_high_variance_anomalies_detected']} high-variance Gate 3 candidates",
            a("bp1", "gate6_governance_summary.json"),
            "Informational - candidates not selected",
        ],
        [
            "F-04",
            "BP2",
            "Low",
            f"Champion vs runner-up not statistically different (paired t-test p = "
            f"{v2['paired_ttest_pvalue']})",
            a("bp2", "gate4_statistical_validation.json"),
            "Disclosed in the report",
        ],
        [
            "F-05",
            "BP4",
            "Info",
            f"{g['bp4']['n_gate3_slow_but_correct_candidates_detected']} slow-but-correct "
            "aggregation candidates",
            a("bp4", "gate6_governance_summary.json"),
            "Re-benchmark on data growth",
        ],
        [
            "F-06",
            "BP5",
            "Medium",
            "Near-zero precision on outcome_2_timely_response_failure at the default threshold",
            a("bp5", "gate6_governance_summary.json"),
            "Open - read with the base rate",
        ],
        [
            "F-07",
            "BP5",
            "Low",
            f"{g['bp5']['n_negligible_strength_fields_detected']} driver fields of negligible "
            "association strength",
            a("bp5", "gate6_governance_summary.json"),
            "Informational",
        ],
        [
            "F-08",
            "BP6",
            "Medium",
            f"Low citation reuse ratio {g['bp6']['open_items']['citation_reuse_ratio']}",
            a("bp6", "gate6_governance_summary.json"),
            "Open item",
        ],
        [
            "F-09",
            "BP6",
            "Medium",
            "Generative model differs from the one that produced the saved Gate 5 artifact "
            f"({g['bp6']['open_items']['gemini_model_env_override_at_gate6_runtime']} at Gate 6)",
            a("bp6", "gate6_governance_summary.json"),
            "Open item - human review gate unchanged",
        ],
        [
            "F-10",
            "BP7",
            "Low",
            f"BP4 unscored rate {g['bp7']['open_items']['bp4_unscored_rate']}",
            a("bp7", "gate6_governance_summary.json"),
            "Open item",
        ],
        [
            "F-11",
            "BP7",
            "Medium",
            f"Agreement with BP3 alone {g['bp7']['open_items']['bp3_agreement_rate']} " "(low by design)",
            a("bp7", "gate6_governance_summary.json"),
            "Disclosed open item",
        ],
        [
            "F-12",
            "BP7",
            "Low",
            f"BP1 optional context coverage {g['bp7']['open_items']['bp1_optional_context_coverage_pct']}%",
            a("bp7", "gate6_governance_summary.json"),
            "Open item",
        ],
    ]
    return rows


def evidence_ledger() -> list[list[Any]]:
    import check_report_consistency as crc

    rows = [
        ["KPI", k.bp.upper(), k.name, k.value, k.source, "headline" if k.headline else "supporting"]
        for k in crc.kpis()
    ]
    for r in scorecard(ROOT):
        rows.append(["threshold", r["unit"], r["criterion"], r["observed"], r["source"], r["result"]])
    s = _j(ROOT / "99_Executive_Rollup/artifacts/99_Executive_Rollup_summary.json")
    rows.append(
        [
            "roll-up",
            "SUITE",
            "documented thresholds met",
            f"{s['documented_thresholds_met']} of {s['documented_thresholds_total']}",
            "99_Executive_Rollup/artifacts/99_Executive_Rollup_summary.json",
            "headline",
        ]
    )
    rows.append(
        [
            "roll-up",
            "SUITE",
            "recommended for production",
            s["recommended_for_production"],
            "99_Executive_Rollup/artifacts/99_Executive_Rollup_summary.json",
            "headline",
        ]
    )
    return rows


def corrections() -> list[list[Any]]:
    return [
        [
            "C-01",
            "1.2.1",
            "reports/00_suite_executive_rollup (all formats)",
            "BP8 Gold tables written",
            "None",
            "7",
            "Helper fixed after the report was rendered; suite roll-up re-run from saved results",
            "notebooks/bp8_executive_product_analytics/artifacts/gate2_gold_table_manifest.json",
        ],
        [
            "C-02",
            "1.2.0",
            "README.md",
            "test count",
            "646 tests (hand-written)",
            "generated count of test functions (scripts/build_site.py)",
            "Stale hand-written figure",
            "tests/**/test_*.py",
        ],
        [
            "C-03",
            "1.2.0",
            "README.md",
            "notebook count",
            "(previous figure not recorded in CHANGELOG 1.2.0)",
            "66 files = 63 gate notebooks + 3 preserved backups",
            "Backups were counted as gate notebooks",
            "notebooks/**/*.ipynb",
        ],
    ]


def environment() -> list[list[Any]]:
    hw = _j(ROOT / "configs/hardware_benchmark_summary.json")["hardware_detected"]
    rows = [["python", hw["python_version"], "laptop run (configs/hardware_benchmark_summary.json)"]]
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.\-\[\]]+)\s*([<>=!~].*)?$", line.strip())
        if m and not line.strip().startswith("#"):
            rows.append([m.group(1), (m.group(2) or "").strip(), "declared in requirements.txt"])
    rows.append(
        [
            "(laptop pip freeze)",
            "pending laptop run",
            "run `pip freeze > governance/environment_snapshot.txt` in the notebook environment",
        ]
    )
    return rows


def build() -> dict[Path, str]:
    p = _j(PROFILE)
    rules = dq_rules()
    results = []
    for r in rules:
        obs = dq_observed(r, p)
        results.append(
            [
                r["id"],
                r["dataset"],
                r.get("column", ""),
                r["rule"],
                r["expect"],
                obs,
                "PASS" if obs == r["expect"] else "FAIL",
                r["documented_in"],
            ]
        )
    n_pass = sum(1 for r in results if r[6] == "PASS")
    contract = data_contract(p)
    dd = [
        ["cfpb", c["name"], c["observed_nulls"], c["observed_distinct"], c.get("note", "")]
        for c in contract["datasets"]["cfpb_complaints"]["columns"]
    ]
    dd += [
        ["banking77", "text", 0, "", "customer message (13-433 chars)"],
        ["banking77", "category", 0, p["banking77"]["categories_found_in_data"], "intent label"],
    ]
    prov = [
        [f["path"].replace("\\", "/"), f["size_bytes"], p["generated_at_utc"], "not committed (gitignored)"]
        for f in p["file_inventory"]
    ]
    for n in ("gate2_gold_table_manifest.json", "gate3_decision_engine_kpi_manifest.json"):
        m = _a("bp8", n)
        for t in m["gold_tables_written"]:
            rel = f"powerbi/gold_tables/{t['filename']}"
            prov.append(
                [
                    rel,
                    (ROOT / rel).stat().st_size if (ROOT / rel).exists() else "",
                    m["generated_at_utc"],
                    f"BP8 gate {m['gate']} ({t['n_rows']} rows)",
                ]
            )
    pol = []
    for bp, (folder, _t) in UNITS.items():
        d = _a(bp, "policy.json")
        pol.append(
            [
                bp.upper(),
                d["generated_at_utc"],
                "Gate 1 policy created",
                f"notebooks/{folder}/artifacts/policy.json",
            ]
        )
    pol.append(
        [
            "BP3",
            _a("bp3", "gate3_fairness_aware_retraining_candidate_v2.json")["generated_at_utc"],
            "Fairness-aware candidates v1/v2 rejected; original champion kept and finding accepted/disclosed",
            "configs/bp3_complaint_escalation_prediction.yaml (governance decision)",
        ]
    )
    for line in (GOV / "model_governance_log.jsonl").read_text(encoding="utf-8").splitlines():
        e = json.loads(line)
        pol.append(
            [
                e["bp_id"].upper(),
                e["checked_at_utc"],
                f"registry governance check passed={e['passed']}",
                "governance/model_governance_log.jsonl",
            ]
        )
    return {
        CFG / "pipeline_config.json": _dump(pipeline_config()),
        CFG / "data_contract.json": _dump(contract),
        CFG / "dq_rules.json": _dump({"rules": rules}),
        GOV
        / "dq_rule_results.csv": _csv_text(
            ["rule_id", "dataset", "column", "rule", "expected", "observed", "result", "documented_in"],
            results,
        ),
        GOV
        / "dq_scorecard.json": _dump(
            {
                "rules": len(results),
                "passed": n_pass,
                "failed": len(results) - n_pass,
                "source": "notebooks/01_data_acquisition_profiling",
            }
        ),
        GOV / "model_inventory.json": _dump(model_inventory()),
        GOV
        / "model_findings.csv": _csv_text(
            ["finding_id", "unit", "severity (assigned in this register)", "finding", "evidence", "status"],
            findings(),
        ),
        GOV
        / "evidence_ledger.csv": _csv_text(
            ["kind", "unit", "item", "value", "source", "role"], evidence_ledger()
        ),
        GOV
        / "data_dictionary.csv": _csv_text(
            ["dataset", "column", "observed_nulls", "observed_distinct", "note"], dd
        ),
        GOV / "data_provenance_log.csv": _csv_text(["path", "size_bytes", "recorded_at_utc", "status"], prov),
        GOV / "policy_change_log.csv": _csv_text(["unit", "at_utc", "change", "source"], pol),
        GOV
        / "correction_register.csv": _csv_text(
            ["correction_id", "release", "where", "figure", "old", "new", "why", "source_of_truth"],
            corrections(),
        ),
        GOV / "environment_packages.csv": _csv_text(["package", "version", "source"], environment()),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    targets = build()
    stale = [p for p, v in targets.items() if not p.exists() or p.read_text(encoding="utf-8") != v]
    if a.check:
        for p in stale:
            print("out of date:", p.relative_to(ROOT).as_posix())
        if stale:
            print("run: python scripts/build_governance.py")
            return 1
        print(f"governance pack and config up to date ({len(targets)} files)")
        return 0
    for p, v in targets.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(v, encoding="utf-8")
    print(f"wrote {len(targets)} files ({len(stale)} changed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
