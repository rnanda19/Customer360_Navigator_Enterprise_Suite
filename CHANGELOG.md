# Changelog

Repo-level build history. Per-BP changelogs (model/gate-level detail) live in `reports/<bp>/CHANGELOG.md`.
Every entry below corresponds to a real milestone logged in `docs/evidence_ledger/EVIDENCE_LEDGER.md`.

## 1.3.0 - 2026-12-30 (Corporate Credit Risk IQ features)
**Added**
- Executive report pack (ADR 0009): `src/reporting/exec_report.py` vendored from Corporate Credit Risk IQ (Amber
  identity, a "Same truth" SHA-256 line on every format, a generic ECharts unit template); `src/reporting/c360_feeds.py`
  builds one feed per business problem from its saved results only; `scripts/build_report_pack.py` renders BP1-BP8 and
  the roll-up to Word, Excel (tables + native charts), PowerPoint, PDF, offline interactive HTML (filters, light/dark)
  and a Power BI pack (empty placeholder `.pbix` + CSVs + build guide) under `reports/<bp>/{html,pdf,word,excel,
  powerpoint,powerbi,charts}/`; each `reports/<bp>/README.md` links every format live on Pages.
- `99_Executive_Rollup/`: per-unit `BP*_rollup.json` records, `99_Executive_Rollup_summary.json`, the roll-up in every
  format; its per-unit figures equal each unit's feed (tested).
- Scorecard (`src/reporting/c360_criteria.py`): **48 of 49 documented thresholds met** - labelled "documented
  thresholds", not "frozen", because no criteria were pre-registered; each cites where the threshold is written
  (registry minimums in `src/mlops/governance.py`, the four-fifths rule, Gate 4/5 reproduction tolerances, Gate 6
  governance flags, ...). The one miss is the disclosed BP3 adverse impact ratio 0.139. In README, site and roll-up;
  per unit in `config/business_problems/<bp>_criteria.json`.
- Governance pack (`scripts/build_governance.py`): model inventory, findings register, evidence ledger, data
  dictionary, data provenance, policy change log, correction register, DQ rules results + scorecard (14 of 14 pass),
  environment packages (declared pins; the laptop `pip freeze` is marked pending). Platform `config/`:
  pipeline config, data contract, DQ rules - all from the profiling and gate artifacts.
- `src/runtime/` (nb_runtime, temp_monitor, temp_sources) copied unchanged from Corporate, with a README; notebooks
  were not edited or re-executed.
- `PROJECT_STRUCTURE.md` (per-unit layout mapping - folders stay locked), README sections "The 8 business problems",
  end-to-end workflow, "Live reports - every unit in every format", "Data and citation"; site scorecard section.
- Tests (`tests/shared/test_report_pack.py`) and CI steps: every format written and carrying the same feed hash, the
  committed pack rendered from today's feeds, roll-up equals units, governance current, thresholds equal the registry.

**Changed**
- `scripts/check_report_consistency.py` also checks the report pack (HTML, PDF, Word, Excel, PowerPoint, Power BI KPI
  table) for every BP and the roll-up; an embedded chart library is ignored when matching values; a percentage
  followed by a full stop is read as a percentage.
- Superseded Dependabot #37 (isort 9.0.2, ruff 0.17.8, mypy 2.5.0, pyflakes 4.0.3 - lint and blocking mypy re-run
  clean) and the patch part of #36 (anchore/sbom-action 0.24.4); action major versions are now ignored by Dependabot
  like Python majors (the release path they change only runs on a tag).
- Lint/bandit skip `src/runtime/` (owner's files kept byte-identical).

## 1.2.1 - 2026-12-29 (cross-format consistency)
- `scripts/check_report_consistency.py`: every BP's headline KPIs are read from the saved results and checked in
  every format (HTML dashboard, Word, Excel, PowerPoint, model card, README, site) and the suite roll-up's per-BP
  statements (tier, champion, decision records, BP8 Gold tables) against each BP's own results; table in
  `reports/consistency_report.md`; CI step + test fail on any CONFLICT or a missing headline KPI.
- Fixed at the root: the committed suite roll-up (generated 2026-09-25) said "None Gold tables written" for BP8 while
  BP8's own Gate 2 manifest lists 7 - the helper had since been fixed, the report never regenerated. The suite
  roll-up notebook reads only saved results, so it was re-run in the cloud with the repository's own code: Word,
  PowerPoint, Excel, HTML and - new, via LibreOffice - PDF now all say 7. Its manifest now records project-relative
  paths only (`portable_paths`), instead of the machine path it would otherwise write.
- README/site report table gains the suite PDF.

## 1.2.0 - 2026-12-29 (platform standard pass)
**Fixed**
- `Docker Build & Run Verification` had failed on `main` since 2 Nov 2026, for two stacked reasons:
  1. root cause (commit `8cc921a`, Phase J part 2): `service_auth.py` began importing `secrets_provider.py`, but the
     Activation Layer Dockerfile copies only the modules it needs and was not updated - the container crashed at
     import (`ModuleNotFoundError: No module named 'services.secrets_provider'`) and never answered `/health`;
  2. masking it from `4f5cdad` on: the new Trivy step ran `install.sh ... v0.36.0`, but `v0.36.0` is the
     trivy-*action* version - the Trivy *CLI* release v0.36.0 has no downloadable assets (HTTP 404), so the job
     failed even earlier, right after the image builds.
  Fixed: the Activation image copies every module it imports (and a test now starts all 8 apps), Trivy runs through
  the commit-pinned `aquasecurity/trivy-action`, and CI builds, readies, smoke-tests and load-tests each container.
- The CI `test` job was green while 3 tests failed: `pytest ... | tee` without `pipefail`. Now `set -o pipefail`;
  the 3 failures fixed at the root - two BP4 tests built a Polars frame from `pl.date(...)` expressions (object
  dtype under Polars 2.x; now real `datetime.date` values) and the BP7 real-artifact test ran against a Git LFS
  pointer (now an honest skip unless `git lfs pull` was done; the container job checks the real file end to end).
- Stale README figures: the hand-written "646 tests" and the static results tables are replaced by a block generated
  from the saved results; notebook count stated as 66 files = 63 gate notebooks + 3 preserved backups.

**Added**
- Shared production gateway for all 8 services (`src/services/platform_security.py`): named rotatable API keys,
  per-client token-bucket rate limit (429 + Retry-After), X-Request-ID, security headers incl. CSP and CORP, JSON
  request logs without client identity, open Prometheus metrics (`c360_*`), `/ready` (503 until the artifact is
  loaded and verified), public load-failure reasons without paths.
- SHA-256 verification of every joblib bundle before unpickling (`models/model_persistence.py`); sidecar written on save.
- BP7: startup row-offset index - point lookups read one line instead of scanning the 542,882,377-byte CSV per
  request; equivalence with the original scan checked on 5,000 random real Complaint IDs (0 mismatches) and in tests.
- BP6: read-only `GET /evidence` (no GenAI call) for smoke/load tests and the MCP server.
- Containers: base image pinned by digest, uid/gid 10001, read-only root, one worker, HEALTHCHECK; full docker
  compose stack with Prometheus, Alertmanager and Grafana; Kubernetes base + staging + production overlays
  (restricted Pod Security, default-deny NetworkPolicy, HPA, PDB, TLS ingress) and a Kyverno verify-images policy.
- Observability: 8 alert rules with promtool unit tests (incl. a BP7 decision-mix drift alert grounded in the
  validated Gate 5 intervention rate 0.768415), Alertmanager (webhook via `url_file`), Grafana dashboard, RUNBOOK.
- CI: lint + blocking mypy on the platform code, tests on Python 3.11 and 3.12, notebook syntax, site `--check`,
  compose/kustomize/kubeconform/Kyverno/promtool/amtool validation, and per service: build -> /ready -> smoke ->
  k6 load test (p95 < 50 ms). Security: pip-audit, Trivy, gitleaks, SBOM, dependency review, ZAP per service.
  Release: 8 signed images with SBOM, provenance, cosign verify, Trivy scan, digest-pinned Kubernetes bundles.
  Deploy: staging -> smoke -> production (approval) -> smoke -> rollback. Scorecard. Grouped monthly Dependabot.
- MLflow registration with the alias following the governance tier; Prefect flow over all gate notebooks;
  MCP server with read-only tools; GitHub Pages site generated from saved results (amber colour identity);
  generated architecture diagram; ARCHITECTURE, ADRs, RUNBOOK, CITATION, community files.

**Changed**
- Local machine paths, usernames and authoring-tool wording removed from notebooks (path text only - no notebook
  re-executed, no output changed), artifacts, docs and code; provenance notes kept as dated historical records.
- black 24.10.0 -> 26.10.1 (PYSEC-2026-2120, PYSEC-2026-2121, CVE-2026-114134).
- mypy over the rest of `src/` is still reported but not blocking (pre-existing typing debt in report generators).

## 2026-09-26
- GitHub repository created and pushed live: `rnanda19/Customer360_Navigator_Enterprise_Suite`.

## 2026-09-25
- BP5, BP6, BP7, BP8 all closed — every gate real-run confirmed end to end.
- Suite-wide executive rollup (`00_suite_executive_rollup`) built, hardened, and real-run confirmed.
- BP1/BP2/BP4 model-persistence notebooks real-run confirmed (previously only sandbox-verified).
- Deployment-readiness-verdict modules delivered and independently spot-checked for BP5/6/7/8.
- One real bug found and fixed in `bp8_gold_table_builders.py` (empty-outcome `pl.concat` crash) —
  confirmed via a live regeneration the same day.
- Repository fully populated and pushed to GitHub for the first time.

## 2026-09-24
- BP3's disparate-impact investigation closed: Tier C proxy-feature audit, two Tier A fairness-aware
  retraining candidates (v1, v2) — both real-run, both rejected on the evidence. Final governance
  decision: accept and disclose (original champion unchanged).
- BP3 and BP4 hardening passes completed (model persistence, FastAPI services, deployment-readiness
  verdict, Docker packaging, CI).
- BP1/BP2 executive rollups retrofitted with the live-computed "Recommended for Production" field.

## 2026-09-23
- BP3 (Complaint Escalation Prediction) and BP4 (Customer Journey Analytics) both closed — all 6 gates +
  executive rollup real-run confirmed for each.
- BP3's real disparate-impact finding first surfaced (adverse impact ratio 0.139, flagged) and disclosed.

## 2026-09-22
- BP1 and BP2 both closed — all 6 gates + executive rollup real-run confirmed for each.
- AMEX-RiskIQ-grade hardening pass started for BP1/BP2 (packaging, model persistence, FastAPI, Docker, CI).

## 2026-09-21
- Project started. Hardware benchmark and data-acquisition/profiling notebooks real-run confirmed.
- BP1 Gates 1-2 built and real-run confirmed.
