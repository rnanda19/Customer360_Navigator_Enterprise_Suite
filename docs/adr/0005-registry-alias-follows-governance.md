# 0005 - The MLflow alias follows the governance tier
**Status:** accepted (2026-12-29)

**Decision.** `mlops/register_model.py` registers BP1-BP3 from saved results and sets the alias from each problem's
own tier: RECOMMENDED FOR PRODUCTION → `champion`, CONDITIONAL → `conditional` (BP3, the disclosed fairness
finding), otherwise `decision-support`. Synthetic CI fixtures are refused. Promotion of a new candidate still goes
through `src/mlops/promotion.py` (explicit approval, audit log, rollback).

**Consequences.** Nobody can read `@champion` for a model whose governance says otherwise.
