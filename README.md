<div align="center">

<img src="docs/assets/banner.svg" alt="Customer360 Navigator" width="100%">

# 🧭 Customer360 Navigator
### Enterprise Complaint, Friction & Journey Intelligence Suite

**Eight real business problems. One shared CFPB dataset. Zero fabricated numbers — including the one time the fairness audit didn't come back clean.**

[![CI](https://img.shields.io/github/actions/workflow/status/rnanda19/Customer360_Navigator_Enterprise_Suite/ci.yml?branch=main&label=CI&labelColor=1f2937&color=f59e0b)](https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite/actions/workflows/ci.yml)
[![Security](https://img.shields.io/github/actions/workflow/status/rnanda19/Customer360_Navigator_Enterprise_Suite/security.yml?branch=main&label=Security&labelColor=1f2937&color=f59e0b)](https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite/actions/workflows/security.yml)
[![CodeQL](https://img.shields.io/github/actions/workflow/status/rnanda19/Customer360_Navigator_Enterprise_Suite/codeql.yml?branch=main&label=CodeQL&labelColor=1f2937&color=f59e0b)](https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite/actions/workflows/codeql.yml)
[![Release](https://img.shields.io/github/actions/workflow/status/rnanda19/Customer360_Navigator_Enterprise_Suite/release.yml?branch=main&label=Release&labelColor=1f2937&color=f59e0b)](https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite/actions/workflows/release.yml)
[![OpenSSF Scorecard](https://img.shields.io/github/actions/workflow/status/rnanda19/Customer360_Navigator_Enterprise_Suite/scorecard.yml?branch=main&label=OpenSSF%20Scorecard&labelColor=1f2937&color=f59e0b)](https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite/actions/workflows/scorecard.yml)
[![MLOps registry](https://img.shields.io/github/actions/workflow/status/rnanda19/Customer360_Navigator_Enterprise_Suite/mlops-verify.yml?branch=main&label=MLOps%20registry&labelColor=1f2937&color=f59e0b)](https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite/actions/workflows/mlops-verify.yml)
[![Vault secrets](https://img.shields.io/github/actions/workflow/status/rnanda19/Customer360_Navigator_Enterprise_Suite/vault-verify.yml?branch=main&label=Vault%20secrets&labelColor=1f2937&color=f59e0b)](https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite/actions/workflows/vault-verify.yml)
[![Python 3.11 | 3.12](https://img.shields.io/badge/python-3.11%20%7C%203.12-fb923c.svg?labelColor=1f2937)](pyproject.toml)
[![Site](https://img.shields.io/badge/site-GitHub%20Pages-f59e0b.svg?labelColor=1f2937)](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/)
[![CRISP-DM](https://img.shields.io/badge/methodology-CRISP--DM-fb923c.svg?labelColor=1f2937)](#methodology)
[![License: Portfolio (All Rights Reserved)](https://img.shields.io/badge/license-Portfolio%20(All%20Rights%20Reserved)-lightgrey.svg?labelColor=1f2937)](LICENSE)
[![Zero Fabrication](https://img.shields.io/badge/policy-zero--fabrication-f59e0b)](#execution-boundary-standing-rule-disclosed-on-purpose)
[![Business problems](https://img.shields.io/badge/business%20problems-8%2F8%20real--run%20confirmed-success)](#business-problems)

**[🗺️ Start here](#start-here-live-suite-dashboard)** · **[⚡ Why it's different](#why-this-repo-is-different)** · **[📊 Real headline results](#at-a-glance)** · **[📈 Live reports](#live-reports-and-dashboards)** · **[⚠️ The fairness finding](#leading-with-the-fairness-finding)** · **[🧭 Business problems](#business-problems)** · **[🔗 Identity, Golden Profile & Observability](#beyond-the-8-business-problems-identity-resolution-golden-profile-activation-and-observability)** · **[🏗️ Architecture](#system-architecture)** · **[🗂️ Structure](#structure)** · **[🚀 Quickstart](#reproducing-this-locally)** · **[📌 What this is / isn't](#execution-boundary-standing-rule-disclosed-on-purpose)**

</div>

<br>

Enterprise AI-driven customer complaint, friction, and journey intelligence platform built on the real CFPB
Consumer Complaint Database (1,048,575 rows) and Banking77 (13,083 rows). Independent professional
portfolio project. Not affiliated with Capital One, PolyAI, or any financial institution.

<br>

## Start Here: Live Suite Dashboard

**[View the live Suite Dashboard](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/00_suite_executive_rollup/00_suite_executive_rollup_dashboard.html)** -
the 00 Suite Executive Rollup comprehends all 8 Business Problems in one place: real headline
metrics, each BP's production tier, and the disclosed fairness finding. Start here for the
clearest roadmap through the whole platform - every other dashboard below is one click away from
it too.

<p align="center">
  <img src="docs/architecture/c360_architecture_diagram.svg" alt="Customer360 Navigator full-suite system architecture: CFPB and BANKING77 feed a shared Gold layer that fans out to BP1-BP5; BANKING77 also feeds BP6's GenAI layer through a PII-screened evidence step; BP2, BP3, BP4 and BP5 feed BP7's decision engine; BP1 through BP5 plus BP7 feed BP8's Power BI Gold-layer aggregation (BP6 is intentionally excluded); BP8 feeds Power BI Desktop and the 00 Suite Executive Rollup, which separately comprehends all eight BPs." width="100%">
</p>

<p align="center"><sub>Full-suite architecture, real data flow only - no illustrative boxes. Deep-dive version (shared-infrastructure table, cross-cutting governance matrix, per-BP status): <a href="docs/architecture/README.md">docs/architecture/README.md</a>.</sub></p>

<br>

## Why this repo is different

Most complaint-analytics portfolios stop at a confusion matrix and a clean-looking accuracy number. This one doesn't.

**A real fairness finding is disclosed, not buried.** BP3's complaint-escalation model came back with a real disparate-impact ratio of 0.139 on a protected-class-adjacent field — flagged against the regulatory four-fifths-rule floor of 0.80. Two rounds of fairness-aware retraining were built, real-run, and **rejected** because the real evidence showed they cost accuracy without closing the gap. The original model ships unchanged, the finding ships in the README, not hidden in an appendix.

**Every "real-run confirmed" claim is independently re-verified, not self-reported.** Every gate result in this repo was cross-checked against the actual on-disk artifact file (hash-verified) or the owner's own pasted console output before being called real — the same discipline applied to every one of the 8 business problems, not just the headline ones.

**No GenAI output is ever auto-applied.** BP6's resolution assistant makes a real, grounded call to Google Gemini, cites its real evidence IDs — and every single recommendation routes to `PENDING_HUMAN_REVIEW` before use. There is no code path that skips the human.

**The deployment-readiness verdict audits the filesystem, not a status flag.** Each business problem's `*_readiness_verdict.py` module recomputes SHA-256 hashes, reloads the persisted model, and re-runs the test suite as a subprocess — it never trusts a config file's own claim that something is done.

<br>

## At a glance

<!-- RESULTS:START (generated by scripts/build_site.py) -->
*Read from the notebooks' saved results by `scripts/build_site.py` - the same numbers as every rollup report (suite rollup generated 2026-12-29).*

| Business problem | Headline | Value | Context | Tier |
|---|---|---|---|---|
| BP1 Customer Intent Classification | test accuracy | **0.8224** | 77-class logistic regression; ROC-AUC 0.9933 | RECOMMENDED FOR PRODUCTION |
| BP2 Customer Friction Classification | test F1-macro | **0.4559** | XGBoost on a heavily imbalanced 4-class friction target | RECOMMENDED FOR PRODUCTION |
| BP3 Complaint Escalation Prediction | held-out PR-AUC | **0.3496** | recall 0.9424; adverse impact ratio 0.139 flagged (< 0.80), disclosed | CONDITIONAL - GOVERNANCE REVIEW REQUIRED |
| BP4 Customer Journey Analytics | issue clusters scored | **37,160** | 29.5x faster than pandas (min time, polars lazy streaming) | RECOMMENDED FOR PRODUCTION |
| BP5 Root-Cause and Driver Analytics | held-out ROC-AUC (outcome 1) | **0.9705** | association study - drivers are associations, never causes | Recommended for Decision-Support Use, With Monitoring |
| BP6 GenAI Resolution Assistant | retrieval coverage | **0.333** | 0 PII rows flagged of 13,083 screened; every answer human-reviewed | RECOMMENDED FOR PRODUCTION |
| BP7 Customer Navigator Decision Engine | adverse impact ratio | **0.908** | not flagged (four-fifths floor 0.80); 1,048,575 decisions, intervention rate 76.84% | RECOMMENDED FOR PRODUCTION |
| BP8 Executive / Product Analytics | Gold Parquet tables | **11** | Power BI executive report over the same governed tables | Build complete (Gold layer + Power BI) |

Suite: **1,048,575** CFPB complaint rows, **13,083** Banking77 rows, **66** notebook files (63 gate notebooks + 3 preserved pre-fix backups), **799** test functions in 56 test files (parametrised cases are counted once).

**Live reports** - dashboards open in the browser, Office files download ([all reports](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/)):

| Business problem | Dashboard | Report | PDF | Workbook | Deck |
|---|---|---|---|---|---|
| 00 Suite rollup | [▶ open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/00_suite_executive_rollup/00_suite_executive_rollup_dashboard.html) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/00_suite_executive_rollup/00_suite_executive_rollup_report.docx) | [▶ open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/00_suite_executive_rollup/00_suite_executive_rollup_report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/00_suite_executive_rollup/00_suite_executive_rollup_workbook.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/00_suite_executive_rollup/00_suite_executive_rollup_deck.pptx) |
| BP1 Customer Intent Classification | [▶ open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/executive_rollup/bp1_executive_rollup_dashboard.html) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/executive_rollup/bp1_executive_rollup_report.docx) | - | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/executive_rollup/bp1_executive_rollup_workbook.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/executive_rollup/bp1_executive_rollup_deck.pptx) |
| BP2 Customer Friction Classification | [▶ open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/executive_rollup/bp2_executive_rollup_dashboard.html) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/executive_rollup/bp2_executive_rollup_report.docx) | - | - | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/executive_rollup/bp2_executive_rollup_deck.pptx) |
| BP3 Complaint Escalation Prediction | [▶ open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/executive_rollup/bp3_executive_rollup_dashboard.html) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/executive_rollup/bp3_executive_rollup_report.docx) | - | - | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/executive_rollup/bp3_executive_rollup_deck.pptx) |
| BP4 Customer Journey Analytics | [▶ open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/executive_rollup/bp4_executive_rollup_dashboard.html) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/executive_rollup/bp4_executive_rollup_report.docx) | - | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/executive_rollup/bp4_executive_rollup_workbook.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/executive_rollup/bp4_executive_rollup_deck.pptx) |
| BP5 Root-Cause and Driver Analytics | [▶ open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/executive_rollup/bp5_executive_rollup_dashboard.html) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/executive_rollup/bp5_executive_rollup_report.docx) | - | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/executive_rollup/bp5_executive_rollup_workbook.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/executive_rollup/bp5_executive_rollup_deck.pptx) |
| BP6 GenAI Resolution Assistant | [▶ open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/executive_rollup/bp6_executive_rollup_dashboard.html) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/executive_rollup/bp6_executive_rollup_report.docx) | - | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/executive_rollup/bp6_executive_rollup_workbook.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/executive_rollup/bp6_executive_rollup_deck.pptx) |
| BP7 Customer Navigator Decision Engine | [▶ open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/executive_rollup/bp7_executive_rollup_dashboard.html) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/executive_rollup/bp7_executive_rollup_report.docx) | - | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/executive_rollup/bp7_executive_rollup_workbook.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/executive_rollup/bp7_executive_rollup_deck.pptx) |
<!-- RESULTS:END -->

<!-- SUITE:START (generated by scripts/build_site.py) -->
## The 8 business problems

**48 of 49 documented thresholds met** across the suite - Customer360 never froze numeric acceptance criteria in advance, so the scorecard uses only thresholds the repository already documents, each cited in `config/business_problems/<bp>_criteria.json`.

| Unit | Question | Champion / method | Headline result | Verdict | Thresholds | Live report |
|---|---|---|---|---|---|---|
| BP1 Customer Intent Classification | Which of 77 intents is a customer message about? | `logistic_regression` | Held-out test accuracy **0.8224** | RECOMMENDED FOR PRODUCTION | 7 of 7 | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/html/BP1_Executive_Report.html) |
| BP2 Customer Friction Classification | How severe is the friction in a complaint? | `xgboost` | Held-out test F1-macro **0.4559** | RECOMMENDED FOR PRODUCTION | 7 of 7 | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/html/BP2_Executive_Report.html) |
| BP3 Complaint Escalation Prediction | Which complaints will need monetary relief (escalation)? | `xgboost` | Held-out test PR-AUC **0.3496** | CONDITIONAL - GOVERNANCE REVIEW REQUIRED | 7 of 8 | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/html/BP3_Executive_Report.html) |
| BP4 Customer Journey Analytics | Which recurring issue clusters need review first? | `polars_lazy_streaming` | Total issue clusters scored **37,160** | RECOMMENDED FOR PRODUCTION | 5 of 5 | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/html/BP4_Executive_Report.html) |
| BP5 Root-Cause and Driver Analytics | Which complaint fields are associated with bad outcomes? | `logistic regression per outcome (association study)` | Held-out ROC-AUC, outcome 1 (intervention) **0.9705** | Recommended for Decision-Support Use, With Monitoring | 5 of 5 | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/html/BP5_Executive_Report.html) |
| BP6 GenAI Resolution Assistant | What cited next action should a reviewer consider? | `taxonomy_bucket_match` | Champion retrieval coverage **0.333** | RECOMMENDED FOR PRODUCTION | 7 of 7 | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/html/BP6_Executive_Report.html) |
| BP7 Customer Navigator Decision Engine | What should happen to each complaint, and why? | `correlation_aware_plus_lr_diagnostic` | Adverse impact ratio **0.908** | RECOMMENDED FOR PRODUCTION | 7 of 7 | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/html/BP7_Executive_Report.html) |
| BP8 Executive / Product Analytics | What does the executive layer show across all problems? | `Gold layer + Power BI (no model)` | Gold Parquet tables **11** | Build complete (Gold layer + Power BI) | 3 of 3 | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp8_executive_product_analytics/html/BP8_Executive_Report.html) |
| **Roll-up** | All eight together | - | 48 of 49 documented thresholds | - | 48 of 49 | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/99_Executive_Rollup/reports/html/ROLLUP_Executive_Report.html) |

## End-to-end workflow

```mermaid
flowchart LR
  D[CFPB complaints + Banking77] --> P[01 profiling + data contract / DQ rules]
  P --> G[Gates 1-6 per business problem: policy, data, benchmark, validation, decision layer, governance]
  G --> R[Saved results: notebooks/*/artifacts JSON/CSV]
  R --> F[One feed per unit: src/reporting/c360_feeds.py]
  F --> X[Word / Excel / PowerPoint / PDF / HTML / Power BI]
  F --> U[99_Executive_Rollup: BP*_rollup.json -> roll-up in every format]
  R --> S[Scorecard + governance pack + site + README]
  R --> A[8 secured APIs -> monitoring, MLflow, MCP agents]
  X --> C[check_report_consistency.py: every format vs saved results]
  U --> C
```

## Live reports - every unit in every format

One feed per business problem renders all six formats (`scripts/build_report_pack.py`); every file carries the feed's SHA-256 ("Same truth" line). The Power BI files are empty placeholders to build in Power BI Desktop from the CSVs and guide next to them (the finished suite dashboard is `powerbi/pbix/Customer360_Navigator_Executive_Report.pbix`).

| Unit | HTML | PDF | Word | Excel | PowerPoint | Power BI | Folder |
|---|---|---|---|---|---|---|---|
| BP1 Customer Intent Classification | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/html/BP1_Executive_Report.html) | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/pdf/BP1_Executive_Report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/word/BP1_Executive_Report.docx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/excel/BP1_Executive_Report.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/powerpoint/BP1_Executive_Report.pptx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp1_customer_intent_classification/powerbi/BP1_Power_BI_Dashboard.pbix) | [`reports/bp1_customer_intent_classification/`](reports/bp1_customer_intent_classification/README.md) |
| BP2 Customer Friction Classification | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/html/BP2_Executive_Report.html) | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/pdf/BP2_Executive_Report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/word/BP2_Executive_Report.docx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/excel/BP2_Executive_Report.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/powerpoint/BP2_Executive_Report.pptx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp2_customer_friction_classification/powerbi/BP2_Power_BI_Dashboard.pbix) | [`reports/bp2_customer_friction_classification/`](reports/bp2_customer_friction_classification/README.md) |
| BP3 Complaint Escalation Prediction | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/html/BP3_Executive_Report.html) | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/pdf/BP3_Executive_Report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/word/BP3_Executive_Report.docx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/excel/BP3_Executive_Report.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/powerpoint/BP3_Executive_Report.pptx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp3_complaint_escalation_prediction/powerbi/BP3_Power_BI_Dashboard.pbix) | [`reports/bp3_complaint_escalation_prediction/`](reports/bp3_complaint_escalation_prediction/README.md) |
| BP4 Customer Journey Analytics | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/html/BP4_Executive_Report.html) | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/pdf/BP4_Executive_Report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/word/BP4_Executive_Report.docx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/excel/BP4_Executive_Report.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/powerpoint/BP4_Executive_Report.pptx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp4_customer_journey_analytics/powerbi/BP4_Power_BI_Dashboard.pbix) | [`reports/bp4_customer_journey_analytics/`](reports/bp4_customer_journey_analytics/README.md) |
| BP5 Root-Cause and Driver Analytics | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/html/BP5_Executive_Report.html) | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/pdf/BP5_Executive_Report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/word/BP5_Executive_Report.docx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/excel/BP5_Executive_Report.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/powerpoint/BP5_Executive_Report.pptx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp5_root_cause_driver_analytics/powerbi/BP5_Power_BI_Dashboard.pbix) | [`reports/bp5_root_cause_driver_analytics/`](reports/bp5_root_cause_driver_analytics/README.md) |
| BP6 GenAI Resolution Assistant | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/html/BP6_Executive_Report.html) | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/pdf/BP6_Executive_Report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/word/BP6_Executive_Report.docx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/excel/BP6_Executive_Report.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/powerpoint/BP6_Executive_Report.pptx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp6_genai_resolution_assistant/powerbi/BP6_Power_BI_Dashboard.pbix) | [`reports/bp6_genai_resolution_assistant/`](reports/bp6_genai_resolution_assistant/README.md) |
| BP7 Customer Navigator Decision Engine | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/html/BP7_Executive_Report.html) | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/pdf/BP7_Executive_Report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/word/BP7_Executive_Report.docx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/excel/BP7_Executive_Report.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/powerpoint/BP7_Executive_Report.pptx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp7_customer_navigator_decision_engine/powerbi/BP7_Power_BI_Dashboard.pbix) | [`reports/bp7_customer_navigator_decision_engine/`](reports/bp7_customer_navigator_decision_engine/README.md) |
| BP8 Executive / Product Analytics | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp8_executive_product_analytics/html/BP8_Executive_Report.html) | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp8_executive_product_analytics/pdf/BP8_Executive_Report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp8_executive_product_analytics/word/BP8_Executive_Report.docx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp8_executive_product_analytics/excel/BP8_Executive_Report.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp8_executive_product_analytics/powerpoint/BP8_Executive_Report.pptx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/reports/bp8_executive_product_analytics/powerbi/BP8_Power_BI_Dashboard.pbix) | [`reports/bp8_executive_product_analytics/`](reports/bp8_executive_product_analytics/README.md) |
| Executive roll-up | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/99_Executive_Rollup/reports/html/ROLLUP_Executive_Report.html) | [open](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/99_Executive_Rollup/reports/pdf/ROLLUP_Executive_Report.pdf) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/99_Executive_Rollup/reports/word/ROLLUP_Executive_Report.docx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/99_Executive_Rollup/reports/excel/ROLLUP_Executive_Report.xlsx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/99_Executive_Rollup/reports/powerpoint/ROLLUP_Executive_Report.pptx) | [download](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/99_Executive_Rollup/reports/powerbi/ROLLUP_Power_BI_Dashboard.pbix) | [`99_Executive_Rollup/reports/`](99_Executive_Rollup/reports/README.md) |

## Data and citation

- **CFPB Consumer Complaint Database** - Consumer Financial Protection Bureau, https://www.consumerfinance.gov/data-research/consumer-complaints/ (public extract, not committed).
- **BANKING77** - Casanueva, Temčinas, Gerz, Henderson and Vulić (2020), https://huggingface.co/datasets/PolyAI/banking77.
- Cite this repository with [`CITATION.cff`](CITATION.cff). Column contract and data-quality rules: [`config/data_contract.json`](config/data_contract.json), [`config/dq_rules.json`](config/dq_rules.json); results in [`governance/dq_rule_results.csv`](governance/dq_rule_results.csv).
<!-- SUITE:END -->

**What "RECOMMENDED FOR PRODUCTION" means here.** Each BP's tier is computed live from its own real gate artifacts (pytest pass/fail, notebook-syntax audit, structural integrity checks), never asserted from the headline metric alone, and never hand-set. BP3 is the only BP whose real Gate artifacts include an ECOA/Reg B disparate-impact check, so BP3 is the only BP that can land in CONDITIONAL - GOVERNANCE REVIEW REQUIRED. For BP1, BP2, BP4, BP6, and BP7, that check does not exist in their own gate artifacts (BP6's Gate 4 explicitly records `ecoa_reg_b_status: NOT_APPLICABLE`; BP2's 6 gates carry no such field at all, since the check was introduced starting with BP3) — so that tier is **structurally unreachable** for them: a passing run resolves to RECOMMENDED FOR PRODUCTION, a failing one resolves directly to NOT RECOMMENDED, never to CONDITIONAL. Concretely, BP2's F1-macro (0.4559, under real 152:1 class imbalance) and BP6's retrieval coverage (0.333) are disclosed in the table above for transparency; they are not the production-readiness gate itself. The real gate checks are. Tiering logic, computed and re-run on every real build: [`src/reporting/bp2_rollup_helpers.py`](src/reporting/bp2_rollup_helpers.py) and [`src/reporting/bp6_rollup_helpers.py`](src/reporting/bp6_rollup_helpers.py).

Full detail, per BP, in `notebooks/<bp>/README.md` and `reports/<bp>/README.md`. Every figure in the block above is regenerated by `python scripts/build_site.py` and checked in CI (`--check`), so it cannot drift from the saved results; [`reports/consistency_report.md`](reports/consistency_report.md) shows the same KPIs checked in every report format and the suite roll-up.

<br>

## Live Reports and Dashboards

Every executive rollup below is a real file committed in this repo - not a mockup, not a template with
numbers dropped in. Click **View live** to open the interactive HTML dashboard directly in your browser,
served through **GitHub Pages** - this repo's own committed files, served as plain static assets so the
real Plotly / inline-JS charts in each dashboard actually draw (an earlier version of these links routed
through htmlpreview.github.io, which strips JavaScript entirely for security and left every chart blank -
switched away from it for that reason).

**GitHub Pages is live** (Settings -> Pages -> Source: "Deploy from a branch" -> `main`, `/ (root)`) -
every **View live** link below resolves directly, no setup needed. Report / Workbook / Deck open GitHub's
own built-in file previewer.

The Gate 7 rollup links for every business problem are in the generated results block under [At a glance](#at-a-glance) (BP2 and BP3 carry no standalone `.xlsx` workbook in their Gate 7 rollup, and BP8 has no Gate 7 dashboard - shown as `-`). The **executive report pack** fills every gap: every business problem and the roll-up in HTML, PDF, Word, Excel, PowerPoint and a Power BI pack - see [Live reports - every unit in every format](#live-reports---every-unit-in-every-format).

<br>

## Leading with the fairness finding

The suite's decision layer (BP7) runs a live ECOA/Regulation B disparate-impact audit against its own
full-population output — not a one-off check, a re-derivation on every run, cross-checked against an
earlier gate's own independently-computed number. On the most recent real run: **adverse impact ratio
0.908127**, against the EEOC four-fifths-rule floor of 0.80 — the audit does **not** flag the model.
Lowest-selection-rate group: Servicemember. Highest: Older American. This isn't a claim of legal
compliance (the pipeline says so explicitly, in its own output) — it's a monitoring signal a human
reviewer can act on, computed the same honest way every time.

That audit exists because BP3 (Complaint Escalation Prediction), the first model upstream to touch a
protected-class-adjacent field, surfaced a real disparate-impact question early (ratio 0.139, flagged),
and every model built after it — BP4, BP5, BP7 — inherited the same check rather than dropping it once
the initial finding was resolved. BP3's own finding was investigated, not patched over: a proxy-feature
audit found no single trained feature explains it, and two fairness-aware retraining candidates were
built, real-run, and rejected on real evidence before the original model was confirmed as final. Full
investigation trail in `notebooks/bp3_complaint_escalation_prediction/README.md`.

<br>

## Business problems

Eight business problems, each with its own real trained model or rule layer, each gated through the same
6-stage governance cycle (Business Understanding → Data/Feature Verification → Model/Rule Benchmark →
Statistical Validation & Explainability → Decision Layer & Reporting → Productization/Monitoring/
Governance), each closing with an executive rollup (dashboard + report + workbook + deck) built from its
own real, live-computed numbers — never a template with numbers dropped in.

<details>
<summary><b>BP1 — Customer Intent Classification</b> (click to expand)</summary>

77-class Banking77 intent taxonomy, TF-IDF text features. Champion: logistic regression. Held-out test
accuracy **0.8224**, F1-macro **0.8221**, ROC-AUC (OVR macro) **0.9933**. All 6 gates + executive rollup
real-run confirmed. Details: [`notebooks/bp1_customer_intent_classification/README.md`](notebooks/bp1_customer_intent_classification/README.md).
</details>

<details>
<summary><b>BP2 — Customer Friction Classification</b> (click to expand)</summary>

4-class ordinal friction severity from structured CFPB fields. Champion: XGBoost, under a real 152:1 class
imbalance. Held-out F1-macro **0.4559**, accuracy **0.755773**. All 6 gates + executive rollup real-run
confirmed. Details: [`notebooks/bp2_customer_friction_classification/README.md`](notebooks/bp2_customer_friction_classification/README.md).
</details>

<details>
<summary><b>BP3 — Complaint Escalation / Intervention Prediction</b> (click to expand)</summary>

Binary intervention prediction. Champion: XGBoost. Held-out PR-AUC **0.3496**, recall **0.9424**. First BP
to carry a live ECOA/Reg B disparate-impact check — real finding (ratio 0.139, flagged), fully
investigated (proxy-feature audit + 2 fairness-aware retraining candidates, both real-run and rejected on
the evidence), final governance decision: accept and disclose. Details:
[`notebooks/bp3_complaint_escalation_prediction/README.md`](notebooks/bp3_complaint_escalation_prediction/README.md).
</details>

<details>
<summary><b>BP4 — Customer Journey / Issue-Cluster Analytics</b> (click to expand)</summary>

No customer identifier exists in the real CFPB schema, so this is explicitly event/issue journey
analytics, never invented longitudinal customer journeys. Champion aggregation engine: Polars
`lazy_streaming`, **29.5x** speedup over a pandas baseline. 37,160 real issue clusters, 41.85% recurring.
Details: [`notebooks/bp4_customer_journey_analytics/README.md`](notebooks/bp4_customer_journey_analytics/README.md).
</details>

<details>
<summary><b>BP5 — Root-Cause & Driver Analytics</b> (click to expand)</summary>

Association-only, never causal — every output is a disclosed statistical association (Cramér's V,
chi-square, closed-form log-odds ratio + Wald CI), cross-checked against `statsmodels`. Two real outcomes
studied. Details: [`notebooks/bp5_root_cause_driver_analytics/README.md`](notebooks/bp5_root_cause_driver_analytics/README.md).
</details>

<details>
<summary><b>BP6 — GenAI Resolution Assistant</b> (click to expand)</summary>

Retrieval-grounded generation over Banking77's real narrative text, with a live call to Google Gemini.
Every recommendation cites real evidence IDs and routes to `PENDING_HUMAN_REVIEW` before use — no
auto-apply code path exists. Details: [`notebooks/bp6_genai_resolution_assistant/README.md`](notebooks/bp6_genai_resolution_assistant/README.md).
</details>

<details>
<summary><b>BP7 — Customer Navigator Decision Engine</b> (click to expand)</summary>

This suite's Next-Best-Action layer: a deterministic, transparent weighted-rule policy
(`src/features/bp7_decision_engine_features.py::score_priority_rule`/`_recommended_action_expr`)
converting BP2/BP3/BP4's real predictions into one of four fixed business actions per complaint —
`ESCALATE_ROOT_CAUSE_REVIEW_RECURRING_CLUSTER`, `ESCALATE_SENIOR_REVIEWER`, `PRIORITY_QUEUE_REVIEW`,
`STANDARD_QUEUE` — plus a `priority_score` and reason codes, never a trained classifier and never a
GenAI call (by design — see the module's own docstring on why UDAAP Section 9 rules that out here).
Full-population real scoring (1,048,575 rows). Adverse impact ratio **0.908127** — passes the
four-fifths floor. Implements `GET /decide/{complaint_id}` (`src/services/bp7_decision_engine_service.py`)
— real, tested, Docker-packaged, and runnable locally today (`docker compose -f
src/services/docker/bp7_decision_engine_service/docker-compose.yml up --build`). **Not currently
behind a public URL** — no BP in this suite is. A one-click deploy is ready when you want it:

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite/tree/main)

See [`RENDER_DEPLOYMENT.md`](RENDER_DEPLOYMENT.md) for exactly what that button does and doesn't
do (it cannot create your Render account or your API key for you — see that doc for why).
Details: [`notebooks/bp7_customer_navigator_decision_engine/README.md`](notebooks/bp7_customer_navigator_decision_engine/README.md).
</details>

<details>
<summary><b>BP8 — Executive/Product Analytics (Power BI Gold Layer)</b> (click to expand)</summary>

Aggregates Gold-layer outputs from BP1-7 into 11 real Power BI-ready Gold Parquet tables (7 from Gate 2,
4 from Gate 3). The interactive 7-page `.pbix` executive report has been built over these same real Gold
tables (zero synthetic data in the model) and is committed in this repo:
[**Download the Power BI report (.pbix)**](powerbi/pbix/Customer360_Navigator_Executive_Report.pbix) -
open directly in Power BI Desktop. No predictive target, no classifier, no GenAI call — never treated as a
ninth modeling problem. Details: [`notebooks/bp8_executive_product_analytics/README.md`](notebooks/bp8_executive_product_analytics/README.md)
and [`powerbi/README.md`](powerbi/README.md) (page-by-page contents, measures, build guide).
</details>

A suite-wide executive rollup (`notebooks/00_suite_executive_rollup/`) consolidates all eight BPs' own real
findings into one dashboard/report/workbook/deck, cross-checking each BP's own recorded production tier
against its own artifact files rather than re-asserting it. Real-run confirmed: 5 of 8 BPs land at
RECOMMENDED FOR PRODUCTION, 1 at CONDITIONAL - GOVERNANCE REVIEW REQUIRED (BP3, disclosed above), 1 at
Recommended for Decision-Support Use With Monitoring (BP5); BP8 has no production-tier concept of its own
(a Gold-layer build, not a decision model).

<br>

## Beyond the 8 Business Problems: Identity Resolution, Golden Profile, Activation, and Observability

Four more layers exist on top of BP1-8, deliberately kept **out** of the 8-BP numbering because
none is a modeling problem over real CFPB data — each is a disclosed, working demonstration of a
piece a full enterprise Customer 360 platform needs beyond prediction and decisioning.

**Identity Resolution → Golden Customer Record** (`src/identity_resolution/`,
[full disclosure](data/synthetic_identity_demo/README.md)).

```
CRM        Bank        Card        Service        Marketing
   \          \           |            /              /
    \----------\----------+-----------/--------------/
                           v
                 Identity Resolution
          (deterministic -> probabilistic/fuzzy)
                           v
                   customer_360_id
                           v
                 Golden Customer Record
```

The real CFPB extract this suite is built on has no customer identifier at all (BP4's own
architecture doc states this — it's why BP4 does event/issue-cluster journey analytics instead of
inventing one). So this is a real deterministic-then-probabilistic entity resolver: exact-match
**deterministic matching** (union-find on email/phone) followed by a disclosed weighted `difflib`
**fuzzy matching** blend that produces a **match confidence** score per candidate pair, run
against a small, hand-authored, **entirely fictional** 14-row/3-source fixture that models what a
core-banking system, a CRM, and a web-signup flow would each say about the same overlapping
customers. Every resolved record carries **source lineage** (which source system and source id
contributed which field) and a disclosed **survivorship rule** (most-recently-updated source wins
per field, ties broken deterministically) for the merged golden record.

**Duplicate detection** is a distinct, disclosed tier from the merge decision itself: pairs scoring above a calibrated review threshold but below the merge threshold are never silently auto-merged and never silently dropped — they're written to their own `duplicate_review_queue.csv` for a human to adjudicate. On a real run: 14 source rows resolve to 9 golden `customer_360_id` records — correctly chaining one fictional customer across all 3 sources, correctly matching two more probabilistically, correctly **declining** to merge a deliberate near-miss pair (score 0.6978), and correctly routing that exact pair to the duplicate-review queue instead of dropping it silently — all proven by the module's own test suite, 23/23 passing. Never joined to, or run against, any real CFPB row anywhere in this project.

**Golden Customer 360 Profile** (`src/identity_resolution/customer_360_profile_demo.py`, [full disclosure](data/synthetic_identity_demo/customer_360_profile/README.md)).

```
                    customer_360_id
                          |
   +----------+-----------+-----------+----------+----------+------------------+
   |          |           |           |          |          |                  |
profile  interactions complaints  risk signals products  journey   recommended actions
```

Each golden `customer_360_id` from the resolver above is expanded into a full profile: real computed `risk_signals` (interaction count, active/total product count, complaint-example count, days since last interaction against a fixed, disclosed reference date) and a real merged-and-sorted `journey` timeline, over 3 new hand-authored **disclosed synthetic** CSVs — interactions, products, and illustrative complaint examples — joined only to the synthetic identity fixture above, never to real CFPB data. Every illustrative complaint example's own `summary` field carries an explicit "FICTIONAL EXAMPLE ONLY" disclosure string, checked by its own test. The `recommended_action` per profile reuses BP7's real 4-value action vocabulary (verified in sync with BP7's real feature module by a drift-guard test) but is explicitly an illustrative demo rule, not BP7's actual trained decision engine run on synthetic data. On a real run: 9 golden profiles assembled, each with its real interaction/product/complaint-example counts and an illustrative recommended action — 10/10 tests passing (counted in the identity_resolution suite's 23/23 above).

**Production API** (`src/services/bp7_decision_engine_service.py`, port 8007). BP7 is the one BP deployed first.

```
Client -> HTTPS -> Authentication -> BP7 FastAPI -> Decision Engine -> Audit
```

Real, tested, Docker-packaged, API-key-authenticated (`C360_API_KEY`), and runnable locally today. **Not currently behind a public URL** — no BP in this suite is; a one-click Render deploy is prepared and ready (see the BP7 section above and [`RENDER_DEPLOYMENT.md`](RENDER_DEPLOYMENT.md)) but genuinely blocked on the repo owner's own Render account/approval action, which this project cannot and does not perform on anyone's behalf.

**Observability / MLOps** (`src/monitoring/`, [full disclosure](MLOPS_OBSERVABILITY.md)).

```
API -> Metrics -> Monitoring -> Drift -> Fairness -> Alert
```

Four real, tested, on-demand modules sitting above BP7's already-real `/metrics` instrumentation: `drift_detection.py` (a real Population Stability Index implementation, demonstrated against this repo's own committed BP8 Gold parquet — a real, disclosed finding that the raw `Product` field's PSI is dominated by a CFPB label rename rather than genuine drift, while the stable `common_taxonomy_bucket` field correctly shows no significant shift); `fairness_monitor.py` (consolidates BP3's and BP7's already-real disparate-impact numbers into one four-fifths-rule view); `model_registry.py` (reads each BP's real champion model/strategy identifier live from its own config, honestly reporting `None` + a note for BP5/BP8 rather than guessing); `alerting.py` (real threshold-evaluation logic against thresholds already used elsewhere in this suite); and, as of Phase D, `prediction_monitor.py` (a real event-level prediction log + real latency/error-rate/label-distribution aggregation — a foundation, not a live-wired service endpoint yet). 31 pytest cases, all passing (23 pre-Phase-D + 8 new). Phase D also adds a real, locally-verified MLflow-backed Model Registry, governance gate, champion-challenger comparison, and promotion/rollback workflow for BP1 — see [`MLOPS_ARCHITECTURE.md`](MLOPS_ARCHITECTURE.md). Still explicitly **not** built: a live-running monitoring loop, a live alert channel, the same registry/governance pipeline re-run against BP2-BP8, or any real external MLflow server/Vault-credential wiring — `MLOPS_OBSERVABILITY.md` and `MLFLOW_DEPLOYMENT_GUIDE.md` name each gap plainly rather than implying it's done.

**Activation — Decision → Action** (`src/services/bp_activation_service.py`, port 8010). BP7
already turns predictions into a decision; this layer demonstrates the next real step — routing
that decision somewhere. It takes BP7's 3 real `recommended_action` values and routes each to a
simulated CRM case, notification, or escalation-queue adapter over a real, inspectable SQLite
event log. Every response field is prefixed `SIMULATED_` and the module's own docstring states
plainly which real systems are never contacted — this is a pattern demonstration, not a claim of
live CRM/banking-system integration. 9/9 tests passing, Docker-packaged like every other service
in this suite.

All four layers, plus every other row in this repo, are in the
[Production Readiness Matrix](docs/PRODUCTION_READINESS_MATRIX.md) with the same real/synthetic
disclosure repeated there.

<br>

## Two more things worth being upfront about

**BP7's flag rate.** The decision engine's `intervention_flag_rate` is 76.8% of the full population. That
number needs context, not a defense: `recommended_action` isn't binary. 75.2% of the population lands in
`ESCALATE_ROOT_CAUSE_REVIEW_RECURRING_CLUSTER` — routing to an automated recurring-cluster root-cause
process, not a per-complaint manual review — and only 1.6% lands in `PRIORITY_QUEUE_REVIEW`, the tier that
actually implies individual human attention. The flag rate is a direct, transparent function of a
data-driven champion weighting scheme (BP4's cluster-tier signal carries 60.65% of the combined score) and
a flat 0.5 threshold on that combined score — every number in that sentence is reproducible from the
pipeline's own output, not tuned after the fact to look good.

**A definitional overlap, not leakage.** A correlation check between BP2's and BP3's predictions on the
full population found a 1.0 escalation-positive rate inside BP2's `LOW_FRICTION` class (2,331 of 1,048,575
rows). That is not a leak: `LOW_FRICTION` and BP3's positive class are both defined on the identical real
CFPB outcome value ("Closed with monetary relief") for that subset — the two labels are tautologically the
same event for those specific rows, not a model finding a shortcut. This was named as an open question in
the decision engine's own Gate 1 planning document, quantified live at Gate 3 (Cramer's V 0.214 overall —
weak), and the resulting redundancy is already discounted in how the champion combines BP2 and BP3, rather
than being silently double-counted.

<br>

## System Architecture

<p align="center"><a href="https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/architecture.html"><img src="docs/architecture/system_architecture.svg" alt="Customer360 Navigator system architecture" width="100%"></a></p>

Generated by `docs/architecture/build_architecture.py` from the saved results (every figure in it is read, not typed);
[zoomable view](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/architecture.html) ·
[3200 px PNG](docs/architecture/system_architecture.png) · C4 views and built-vs-target in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) · decisions in [`docs/adr/`](docs/adr/README.md) · operations in
[`docs/RUNBOOK.md`](docs/RUNBOOK.md).

### Production platform (v1.2.0)
| Area | What is in the repository |
|---|---|
| Serving | 8 FastAPI services, one container each (BP1-BP7 + simulated Activation Layer): SHA-256-verified model bundles, named rotatable API keys, per-client rate limit (429 + Retry-After), security headers, X-Request-ID, JSON logs with no client identity, `/ready` gating, open Prometheus metrics |
| Containers | base image pinned by digest, uid/gid 10001, read-only root, one worker, HEALTHCHECK; `docker compose up` runs all 8 with Prometheus, Alertmanager and Grafana |
| Kubernetes | Kustomize base + staging + production: restricted Pod Security, default-deny NetworkPolicy, HPA, PDB, TLS ingress, readiness on `/ready`; Kyverno admits only signed images |
| Observability | 8 alert rules with promtool unit tests (incl. BP7 decision-mix drift vs the validated 76.84% intervention rate), Alertmanager, Grafana dashboard, runbook |
| Delivery | CI per service: build → ready → smoke → k6 (p95 < 50 ms); security scans incl. ZAP per service; signed releases with SBOM and provenance; staged deploy with rollback |
| MLOps and agents | MLflow alias follows the governance tier (BP3 → `conditional`); Prefect flow over all gate notebooks; MCP server with read-only tools |

CI honesty note: BP1-BP4's real artifacts are gitignored, so CI runs those four containers on **synthetic, labelled
fixtures** (`scripts/make_ci_fixtures.py`) - their CI latency proves the serving stack, not the real models. BP5-BP7
and the Activation Layer run on the real committed artifacts (BP7 on the 542,882,377-byte Git LFS file).

For the fully-labeled deep-dive version of that same mechanism - plus the shared-infrastructure
table, the cross-cutting ECOA/Reg B / UDAAP / NIST AI RMF / GLBA governance matrix, and the
per-BP gate-by-gate status table - see [`docs/architecture/README.md`](docs/architecture/README.md).

**One-page version for a time-constrained reader:** [`docs/architecture/EXECUTIVE_ARCHITECTURE_SUMMARY.md`](docs/architecture/EXECUTIVE_ARCHITECTURE_SUMMARY.md)
- a single layered diagram naming the real technology per layer, plus an explicit real-vs-synthetic
table (the Identity Resolution and Activation layers are disclosed there as synthetic/simulated,
never claimed as live integrations). **Per-BP evidence table:**
[`docs/PRODUCTION_READINESS_MATRIX.md`](docs/PRODUCTION_READINESS_MATRIX.md) - model, validation
method, fairness result, explainability method, API, Docker, real pytest counts, monitoring, and
production tier for all 8 BPs plus the Identity Resolution and Activation layers, every cell
sourced from a real artifact in this repo.

<br>

## Structure

`notebooks/` — one folder per BP, one notebook per gate, each with a real README. `src/{taxonomy,features,
models,reporting,services,deployment,genai,utils}` — the shared component library, imported from BP1
onward: `taxonomy`/`features` are the data-preparation layer (raw CFPB/BANKING77 columns in,
engineered features out), `models` is the modeling layer (training + persistence), `deployment` +
`services` are the decisioning layer (readiness gates, the 7 live FastAPI services, and BP7's
deterministic Next-Best-Action rule engine — see [BP7](#bp7--customer-navigator-decision-engine)
below), and `reporting` is this suite's presentation layer (dashboards/reports/workbooks/decks —
there is no separate web frontend; BP8's Power BI layer plays that role, see Business problems
above). `configs/` — per-BP YAML, gate results appended as marker-delimited blocks. `reports/` —
MODEL_CARD.md, CHANGELOG.md, and each BP's executive rollup (dashboard/report/workbook/deck).
`powerbi/gold_tables/` — BP8's Python-built Gold/semantic layer, plus `powerbi/pbix/` — the built,
committed 7-page interactive `.pbix` executive report over those same real tables. `tests/` — the test-function count in the generated results block
mirroring `src/` 1:1. `docs/` — architecture notes, BRD/FRD, data dictionary, and `evidence_ledger/EVIDENCE_LEDGER.md`,
the append-only record of every real run. `scripts/` — the notebook-syntax and structural-check tooling
every gate uses, plus `build_site.py` (site + README results), `smoke_test.py`, `make_ci_fixtures.py`.
`config/` (pipeline config, data contract, DQ rules, per-unit documented-threshold policies), `governance/` (model inventory, findings register, evidence ledger, data dictionary, provenance, policy change and correction registers, DQ results, environment packages), `99_Executive_Rollup/` (per-unit roll-up records and the roll-up in every format), `src/runtime/` (notebook WARP limits and temperature monitor), `scripts/build_report_pack.py` and `scripts/build_governance.py` - the per-unit layout mapping is in [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md).
`.github/workflows/` — `ci.yml` (lint, blocking mypy on the platform, tests on 3.11/3.12, notebook syntax, site
check, compose/Kubernetes/alert-rule validation, and per service: build → `/ready` → smoke → k6 load test),
`security.yml` (pip-audit, Trivy, gitleaks, SBOM, dependency review, ZAP per service), `codeql.yml`,
`release.yml` (8 signed images + digest-pinned Kubernetes bundles), `deploy.yml` (staging → production with
rollback), `scorecard.yml`, `mlops-verify.yml` and `vault-verify.yml` — plus grouped `.github/dependabot.yml`,
issue forms and the PR template. `docker-compose.yml` (repo root) — all 8 services with Prometheus, Alertmanager
and Grafana; `deploy/k8s/` and `deploy/observability/` — Kubernetes and monitoring; `agents/`, `mlops/`,
`orchestration/` — MCP server, MLflow registration, Prefect flow. `.env.example` — every real environment variable this codebase reads
(`C360_PROJECT_ROOT`, `C360_API_KEY`, `GEMINI_API_KEY`, `GEMINI_MODEL`), nothing illustrative.

<br>

## Reproducing this locally

```bash
python -m pip install -e .          # editable install of src/ (setuptools src-layout)
python -m pip install -r requirements.txt
jupyter lab                          # or notebook — run notebooks in gate order, G1 through G6/G7
```

A root `docker-compose.yml` builds and runs all 8 FastAPI services (BP1-BP7 plus the simulated Activation Layer; BP8 has no service) with Prometheus, Alertmanager and Grafana — `git lfs pull` (for BP7's Gate 5 CSV), then `docker compose up --build`. Copy `.env.example` to `.env` first and set `C360_API_KEY` (every service requires it, or named keys in `C360_API_KEYS` — see [SECURITY.md](SECURITY.md); `/`, `/health`, `/ready` and `/metrics` stay open with no key) — also set a real `GEMINI_API_KEY` if you're bringing up BP6.

Each notebook resolves its own project root (env override, else a bounded upward walk for a directory
containing both `configs/` and `src/`) rather than assuming a fixed path. `pytest tests/ -v` runs the full
suite (the deduplicated full-suite test-function count is in the generated results block - the Production Readiness Matrix's per-BP counts each re-include shared/common test files, so summing them across all 8 BPs overcounts; the earlier hand-written figure went stale as tests were added and is no longer quoted). Docker Compose files for
each BP's inference/decision service live under `src/services/docker/` — built and validated in CI, never
run behind a live public endpoint (see [Execution boundary](#execution-boundary-standing-rule-disclosed-on-purpose)
below).

<br>

## Execution boundary (standing rule, disclosed on purpose)

Every notebook here is generated by an AI assistant (the authoring assistant) but **executed only by the project owner, on
their own machine**. No claim in this repository's reports comes from a simulated or assistant-run
pipeline — every metric, chart, and verdict is produced by a real run the owner triggered and independently
verified, logged in the Evidence Ledger with file hashes. This boundary is enforced as a standing rule, not
an informal habit.

This also isn't a live production deployment. Every BP's FastAPI service (BP1-7) is real, Dockerized, and
covered by real tests (including end-to-end `TestClient` runs against the actual persisted model bundle),
and every Docker Compose file is CI-validated — but none of them has ever been run behind a live public
endpoint. That's an honest, disclosed gap, not an implied claim.

<br>

## Methodology

This suite's 6-gate governance cycle ([Business problems](#business-problems), above) is a concrete
implementation of three named, industry-standard delivery frameworks — made explicit here so the
suite is auditable against those frameworks, not just an internal checklist. Full detail:
[`docs/master_plan/Customer360_Navigator_Master_Execution_Plan_v2.docx`](docs/master_plan/Customer360_Navigator_Master_Execution_Plan_v2.docx),
Section 10.

**CRISP-DM.** Each gate is one CRISP-DM phase: Gate 1 (Business Understanding & Policy) → *Business
Understanding*; Gate 2's first half (real column-by-column CFPB/BANKING77 verification before any
code is written) → *Data Understanding*; Gate 2's second half (vectorized taxonomy mapping and
feature engineering in the shared `src/features/` module) → *Data Preparation*; Gate 3
(classifier/model benchmark, champion selection by mean CV metric) → *Modeling*; Gate 4 (bootstrap
CI, calibration, confusion matrix, explainability) → *Evaluation*; Gates 5–6 (decision/GenAI layer +
Power BI packaging, then production packaging & governance) → *Deployment*.

**SMART.** Every business problem's objective is Specific, Measurable, Achievable, Relevant and
Time-bound — e.g. BP1/BP2: classify real CFPB complaints into BANKING77-mapped intents and a
documented friction taxonomy, measured by F1/precision/recall/confusion matrix on a held-out real
split; achievable from the confirmed CFPB + BANKING77 schemas; relevant as the foundation every
downstream BP consumes; time-bound to its sprint (Master Plan Section 10.2 has the per-BP-cluster
breakdown). The same discipline also drives a real, generated feature of this suite: every BP's
executive rollup (dashboard + report + workbook + deck) includes data-grounded "SMART Suggestions" —
see `src/reporting/bp1_rollup_helpers.py` through `bp7_rollup_helpers.py` and
`suite_rollup_helpers.py` — never a templated recommendation dropped in after the fact.

**WARP.** The standing runtime-performance discipline applied throughout this suite's own build:
vectorization and zero-copy I/O (Polars over Python-level row loops), `category`/`float32` dtypes,
Parquet over CSV for any reused data, Numba `@njit(parallel=True)` for a loop that genuinely can't
be vectorized, resource ceilings capped at 92% RAM / 95% CPU — never 100% (a hard safety ceiling: a
full-utilization run has hung a machine before, so this is enforced as a cap, never an aspirational
target) — and reused thread/process pools with `psutil` core-affinity pinning. Extended with
NLP-specific levers this suite needed for the first time: batched inference through every classifier
and the GenAI assistant, `nlp.pipe` for spaCy, fast Rust-backed tokenizers, and embedding caching
keyed by complaint ID + model-version hash. Real numbers and the actual ceilings: `BENCHMARKS.md`,
`configs/resource_limits.yaml`, `src/utils/performance_setup.py`.

Also standing throughout this build: zero-fabrication and the execution boundary above, plus the
Evidence Ledger tracking every real, verified run. See `ROADMAP.md` for the build history and
`BENCHMARKS.md` for real hardware/runtime numbers.
</content>
