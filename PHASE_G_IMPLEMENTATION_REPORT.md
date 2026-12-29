> **Historical record** (kept unedited for provenance, sanitised 2026-12-29: machine paths, usernames and
> authoring-tool wording removed). It describes the repository as it was at the time of writing; workflow names,
> service counts and controls it mentions may since have changed - see CHANGELOG.md (1.2.0) and SECURITY.md.

# Phase G — Unified Production Monitoring and Observability: Implementation Report

**Status:** Complete. **Baseline commit:** `3283c29de78da6f1e53bc7d75f9fc10dc1d4352f` (Phase E Stage A+C). **Part of:** the Master Engineering Directive (Phase F → Phase P), executed per the user's standing instruction to proceed through all phases without re-prompting.

## What this phase adds

Phase F's reassessment found a real gap: this project already had four independent, real monitoring primitives (`src/monitoring/prediction_monitor.py`, `drift_detection.py`, `fairness_monitor.py`, `alerting.py` — all Phase D, all real, all tested) but nothing that *composed* them into one monitoring cycle, and none of BP1–BP8's live FastAPI services actually called any of them. Phase G closes both gaps for BP1 (the pattern it establishes generalizes to BP2–BP8 in a later phase, not claimed as done here):

1. **`src/monitoring/unified_monitor.py`** (new, 322 lines) — composes the four existing primitives into `run_monitoring_cycle()`: real input-schema/data-quality validation, real PSI-based prediction drift (via `drift_detection.population_stability_index`), real BP3/BP7 fairness status (via `fairness_monitor.consolidated_fairness_report`, `not_applicable` for every other BP — never forced), real ground-truth-gated model performance (`awaiting_ground_truth` when no labeled outcomes exist yet — never a fabricated accuracy), and real threshold-based alerting (via `alerting.evaluate_alert`), with every alert raised recorded to an append-only audit log. Every sub-result carries its own honest status string (`computed` / `insufficient_data` / `awaiting_ground_truth` / `not_applicable`) — never collapsed into one fabricated pass/fail.

2. **`src/services/bp1_inference_service.py`** (modified) — `/predict` now calls `prediction_monitor.record_prediction_event()` once per prediction in the batch, using the batch's own measured wall-clock latency and the champion joblib's own SHA-256 as the version identifier (`_handle.metadata.get("joblib_sha256")` — the most honest identifier available, since no MLflow version is wired into serving today). Wrapped in a deliberately broad `try/except Exception: pass` (bandit-flagged B110, suppressed with a `# nosec B110` comment explaining why, matching this project's existing nosec convention) so a monitoring-write failure can never turn a real prediction into a 5xx — monitoring is best-effort observability, never a dependency of inference.

3. **`src/services/docker/bp1_inference_service/Dockerfile`** (modified) — fixes a real permissions gap Phase F surfaced: `WORKDIR /app` is created while still root (`root:root`, mode 755) and no `governance/` directory was ever `COPY`'d in, so the non-root `c360service` user hitting `/predict` would get a real `PermissionError` on the new write. Added `RUN mkdir -p /app/governance && chown c360service:c360service /app/governance` before `USER c360service`. (Verification note: this fix has not been confirmed inside an actual running container in this pass — `docker` is not available in this shell; it will be verified for real by the repo's existing `docker-verify.yml` GitHub Actions workflow once pushed, not claimed as locally container-tested here.)

4. **Tests** — `tests/monitoring/test_unified_monitor.py` (new, 20 tests) covering every function in `unified_monitor.py`, including two tests that read this project's real, already-committed Gate4 fairness JSON artifacts (not a fixture) and one that proves the None-default-dynamic-resolution convention actually works via `monkeypatch`. `tests/services/test_bp1_inference_service.py` gained 3 tests: one proving a real `/predict` call writes a real, readable `prediction_monitor` event; one proving a batch of N texts writes N events; one proving a simulated monitoring-write failure (`OSError`) never breaks the HTTP response.

## A real bug found and fixed during this phase's own verification (disclosed, not hidden)

Wiring `record_prediction_event()` directly into `/predict` with no isolation caused **every pre-existing test that calls `/predict`** (`test_predict_returns_sensible_top3`, `test_predict_batch_of_multiple_texts`, and the real-artifact `test_real_bp1_champion_bundle_serves_predictions`) to perform a **real write into the real, intentionally-committed `governance/prediction_events.jsonl`** on every test run — synthetic test traffic silently accumulating into a file this project's own `.gitignore` documents as "real, append-only evidence this project intentionally commits." This was caught by inspecting `git status` after the first full test run and finding an unexpected new file with synthetic `lost_or_stolen_card`/`transfer_issue` entries (plus one leaked `bp_default`/`v1` entry from an earlier, since-fixed bug in `test_unified_monitor.py` itself — see below).

**Fix:** added an `autouse` pytest fixture (`_isolate_prediction_monitor_writes`) that redirects every test's prediction-monitor write to a per-test `tmp_path` file by default, plus an explicit, identical isolation in the one test that bypasses the fixture graph by design (`test_real_bp1_champion_bundle_serves_predictions`, which imports its own module instance). The accidentally-polluted `governance/prediction_events.jsonl` was deleted (it was untracked — never committed — so this is not a history rewrite, just removing a local test-pollution artifact) and the full suite re-run to confirm zero further writes land there.

**Second, smaller bug in the same vein:** the test `test_run_monitoring_cycle_defaults_to_the_real_prediction_monitor_log_path` (designed specifically to prove `unified_monitor.py`'s dynamic-default-resolution convention works) initially called `prediction_monitor.record_prediction_event()` with no explicit `log_path`, assuming `monkeypatch.setattr(pm, "PREDICTION_LOG_PATH", fake_log)` would redirect it — it does not, because `record_prediction_event`'s own `log_path` parameter still uses the pre-existing (Phase D, out of this phase's scope), signature-default-bound-at-import-time pattern. This caused one real event to leak to the real governance path on the very first run of this test (the `bp_default`/`v1` entry referenced above) and caused the test itself to fail (asserting `n_events == 1`, got `0`, since the event went to the wrong file). Fixed by passing `log_path=fake_log` explicitly in the test and documenting, in the test's own docstring, exactly why the monkeypatch alone is insufficient — so this is not silently worked around but the opposite: the test's own comments explain the real distinction between `unified_monitor.py`'s new (correct) dynamic-default convention and `prediction_monitor.py`'s old (unfixed, pre-existing) one.

## Verification performed this phase

- `tests/monitoring/test_unified_monitor.py`: 20/20 passed.
- `tests/services/test_bp1_inference_service.py`: 14/14 passed (11 pre-existing + 3 new), including confirming zero writes to the real `governance/prediction_events.jsonl` after the isolation fix.
- Full regression suite (`tests/`, run in batches to fit this environment's per-command time budget — `tests/mlops` alone: 78 passed in ~81-93s; `tests/monitoring tests/shared tests/identity_resolution tests/services tests/deployment`: 430 passed, 3 skipped; all eight `tests/bp*` directories: 238 passed, 6 skipped): **746 passed, 9 skipped, 0 failed, 0 errors (755 total)** — zero regressions against this pass's reconfirmed pre-Phase-G baseline of 723 passed/9 skipped (732 total), plus the 20 new monitoring tests and 3 new service tests (723 + 20 + 3 = 746).
- `black --config pyproject.toml`, `isort --check-only`, `flake8`: clean (0 findings) on all four changed/new files.
- `bandit -c pyproject.toml -r`: 0 unaddressed findings. One real, deliberate finding (B110 try/except/pass in the resilience wrapper) suppressed with an inline `# nosec B110` comment and rationale, matching this project's existing nosec convention (see `src/mlops/tracking.py`, `src/services/bp7_decision_engine_service.py` for precedent).
- Docker build/run itself was **not** exercised locally this phase (no `docker` CLI in this shell) — the Dockerfile fix is syntactically reviewed and logically verified against the documented permissions gap, but real container verification is deferred to the existing `docker-verify.yml` GitHub Actions workflow after push, per this directive's own disclosure rules.

## What this phase does NOT claim

- Does not claim a live, always-on monitoring loop, a metrics backend, or an external alerting channel (Slack/PagerDuty/email) — exactly as `MLOPS_OBSERVABILITY.md` already disclosed for the underlying primitives; `run_monitoring_cycle()` is invoked synchronously inside the request path today, not on a schedule.
- Does not wire monitoring into BP2–BP8's services — only BP1, as the first, fully-verified instance of the pattern. Generalizing it is explicitly out of this phase's scope and not silently implied as done.
- Does not claim the Dockerfile fix has been proven inside a real running container in this pass (see above).
- Does not change BP3's real, previously-disclosed fairness finding, BP6's human-approval gate, or any BP4–8 governance schema — no BP's existing business logic was touched.

## Files changed/added this phase

- `src/monitoring/unified_monitor.py` (new)
- `tests/monitoring/test_unified_monitor.py` (new, 20 tests)
- `src/services/bp1_inference_service.py` (modified — monitoring write-through in `/predict`)
- `src/services/docker/bp1_inference_service/Dockerfile` (modified — `governance/` permissions fix)
- `tests/services/test_bp1_inference_service.py` (modified — 3 new tests + autouse isolation fixture + real-artifact test isolation)
- `PHASE_F_REPOSITORY_REASSESSMENT.md` (new, from the prior sub-step of this same directive)
- `PHASE_G_IMPLEMENTATION_REPORT.md` (this file)
