# Architecture decision records

| # | Decision | Status |
|---|---|---|
| [0001](0001-one-container-per-business-problem.md) | One container per business problem, one worker per container | Accepted |
| [0002](0002-verify-model-fingerprint-before-loading.md) | Verify the SHA-256 fingerprint before unpickling a model bundle | Accepted |
| [0003](0003-shared-gateway-module.md) | One shared gateway module for auth, rate limit, headers, metrics and readiness | Accepted |
| [0004](0004-bp7-row-offset-index.md) | BP7 serves precomputed decisions through a startup row-offset index | Accepted |
| [0005](0005-registry-alias-follows-governance.md) | The MLflow alias follows the governance tier | Accepted |
| [0006](0006-ai-agents-through-governed-apis.md) | AI agents use read-only tools over the governed APIs; no GenAI write path | Accepted |
| [0007](0007-synthetic-ci-fixtures-for-gitignored-models.md) | CI uses labelled synthetic fixtures where the real models are gitignored | Accepted |
| [0008](0008-site-generated-from-saved-results.md) | README results, site and diagram are generated from saved results | Accepted |
| [0009](0009-one-feed-every-format.md) | One feed per business problem renders every report format (from Corporate Credit Risk IQ) | Accepted |
