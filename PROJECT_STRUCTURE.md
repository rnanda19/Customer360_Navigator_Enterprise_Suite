# Customer360 Navigator - Project Structure

This repository keeps the folder layout frozen on 2026-09-21 (`PROJECT_STRUCTURE_LOCKED.md`: notebooks and their
saved results write paths into configs and summary JSONs, so folders are never moved). The Corporate Credit Risk IQ
per-unit layout (`BPn/{README.md, config/, artifacts/, docs/, models/, notebooks/, reports/}`) is therefore provided
as a **mapping**, not by moving files - every old path and every live Pages link keeps working.

## Platform layout

| Path | Purpose |
|---|---|
| `notebooks/` | `00_hardware_benchmark`, `01_data_acquisition_profiling`, one folder per business problem (gate notebooks + `artifacts/` saved results), `00_suite_executive_rollup` |
| `config/` | Platform config (Corporate pattern): `pipeline_config.json`, `data_contract.json`, `dq_rules.json`; `business_problems/<bp>_criteria.json` = each unit's documented-threshold policy |
| `configs/` | Per-BP gate YAML written by the notebooks, `resource_limits.yaml` (WARP ceilings), taxonomy mappings |
| `src/reporting/` | `exec_report.py` (vendored from Corporate Credit Risk IQ - one feed -> Word, Excel, PowerPoint, PDF, HTML, Power BI), `c360_feeds.py` (per-unit feeds from saved results), `c360_criteria.py` (scorecard), the Gate 7 rollup helpers and templates |
| `src/runtime/` | `nb_runtime.py`, `temp_monitor.py`, `temp_sources.py` (WARP limits and temperature monitor, from Corporate) |
| `src/{taxonomy,features,models,genai,services,deployment,mlops,monitoring,identity_resolution,utils}` | Shared component library and the 8 secured services |
| `reports/<bp>/` | Unit reports: Gate 7 `executive_rollup/` (dashboard, report, workbook, deck), the section-12 report pack `{html,pdf,word,excel,powerpoint,powerbi,charts}/`, `MODEL_CARD.md`, `CHANGELOG.md`, `README.md` (links every format live) |
| `reports/00_suite_executive_rollup/` | Gate 7 suite roll-up (dashboard, report, PDF, workbook, deck) |
| `99_Executive_Rollup/` | Executive roll-up (Corporate pattern): `artifacts/BP1..BP8_rollup.json` + `99_Executive_Rollup_summary.json`, `reports/` in every format |
| `governance/` | Governance pack: model inventory, findings register, evidence ledger, data dictionary, provenance, policy change log, correction register, DQ results/scorecard, environment packages, MLOps audit logs |
| `powerbi/` | BP8 Gold tables (`gold_tables/`), the built suite `.pbix` (`pbix/`), DAX/Power Query build files |
| `models/<bp>/` | Model folders (trained bundles gitignored; committed files are labelled synthetic CI fixtures - ADR 0007) |
| `scripts/` | `build_report_pack.py`, `build_governance.py`, `build_site.py`, `check_report_consistency.py`, notebook syntax check, smoke test, CI fixtures |
| `deploy/`, `docker-compose.yml` | Kubernetes (base/staging/production, Kyverno) and observability (Prometheus, Alertmanager, Grafana) |
| `agents/`, `mlops/`, `orchestration/` | MCP server, MLflow registration, Prefect flow |
| `docs/` | Architecture (C4), ADRs, runbook, BRD/FRD/RTM, data dictionary, evidence ledger, master plan |
| `tests/`, `.github/` | Tests; CI, security, CodeQL, release, deploy, Scorecard, MLOps/Vault verification workflows; Dependabot |

## Per-unit mapping (Corporate `BPn_...` layout -> this repository)

| Corporate per-unit folder | Customer360 path (for unit `<bp>` = e.g. `bp3_complaint_escalation_prediction`) |
|---|---|
| `BPn/README.md` | `notebooks/<bp>/README.md` (unit overview) and `reports/<bp>/README.md` (reports + live links) |
| `BPn/config/` (unit policy: frozen thresholds/criteria) | `config/business_problems/bpN_criteria.json` (documented thresholds, cited) + `notebooks/<bp>/artifacts/policy.json` (Gate 1 policy) + `configs/<bp>.yaml` |
| `BPn/artifacts/` (saved results) | `notebooks/<bp>/artifacts/` |
| `BPn/docs/` (model card) | `reports/<bp>/MODEL_CARD.md` (BP8 has no model: `reports/bp8_executive_product_analytics/README.md`) |
| `BPn/models/` | `models/<bp>/` |
| `BPn/notebooks/` | `notebooks/<bp>/` |
| `BPn/reports/{word,excel,powerpoint,pdf,html,powerbi,charts}/` | `reports/<bp>/{word,excel,powerpoint,pdf,html,powerbi,charts}/` |
| `BPn/reports/README.md` | `reports/<bp>/README.md` (generated block between `REPORT-PACK` markers) |
| `99_Executive_Rollup/` | `99_Executive_Rollup/` (same) - the older Gate 7 suite roll-up stays in `reports/00_suite_executive_rollup/` |

## Business problems
1. BP1 Customer Intent Classification (Banking77, 77 intents)
2. BP2 Customer Friction Classification (CFPB)
3. BP3 Complaint Escalation Prediction (CFPB; disclosed fairness finding)
4. BP4 Customer Journey Analytics (issue-cluster journeys)
5. BP5 Root-Cause and Driver Analytics (associations, not causes)
6. BP6 GenAI Resolution Assistant (human approval required)
7. BP7 Customer Navigator Decision Engine
8. BP8 Executive / Product Analytics (Gold layer + Power BI)

Results, the scorecard and every live report link are in the README (generated from the saved results by
`scripts/build_site.py`).
