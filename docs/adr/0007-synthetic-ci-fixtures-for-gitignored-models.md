# 0007 - CI uses labelled synthetic fixtures where the real models are gitignored
**Status:** accepted (2026-12-29)

**Context.** `models/**/*.joblib` and `*.parquet` are gitignored by design; the real BP1-BP3 bundles and the BP4 index
exist only where the persistence notebooks ran. CI must still prove each container builds, verifies, turns ready,
authenticates and meets the latency objective.

**Decision.** `scripts/make_ci_fixtures.py` fits tiny models on invented rows through the real `save_model_bundle()`
path; each is labelled `synthetic_fixture: true` and `SYNTHETIC_CI_FIXTURE_*`, never committed, and never overwrites a
real bundle. Real-artifact tests skip when only a fixture is present; MLflow registration refuses fixtures.

**Consequences.** CI latency and smoke results for BP1-BP4 describe the serving stack, not the real models' accuracy
or speed. BP5-BP7 and the Activation Layer run on the real committed artifacts.
