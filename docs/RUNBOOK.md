# Customer360 Navigator operations runbook

What to do when an alert fires, how to release, deploy, roll back, rotate keys and change a model. Every command is
run from the repository root. Kubernetes namespaces: `customer360` (production) and `customer360-staging`.
Deployments are named `c360-<service>` (`c360-bp1-inference-service` ... `c360-activation-service`).

## 1. Alerts

Prometheus evaluates `deploy/observability/alerts.yml` every 15 s (unit-tested by `alerts_test.yml`); Alertmanager
sends them to the on-call webhook. Every alert carries the `service` label (bp1 ... bp7, activation).

| Alert | Severity | What it means | First steps |
|---|---|---|---|
| **C360ServiceDown** | critical | Prometheus cannot scrape a service for 1 minute | `kubectl -n customer360 get pods` · `describe pod` · `logs <pod> --previous`. A new version crash-looping: roll back (section 4). |
| **C360ArtifactNotLoaded** | critical | The service runs without its verified model bundle / artifact; protected routes answer 503 and `/ready` takes the pod out of the Service | `curl https://<host>/<svc>/ready` gives the public reason. "not found": the image was built without the artifact (BP1-BP4 bundles are gitignored; BP7 needs `git lfs pull` before the build) - roll back. "fingerprint mismatch": next row. |
| **C360ModelIntegrityFailure** | critical | A joblib bundle did not match its SHA-256 fingerprint and was refused before unpickling | **Security incident.** Do not override with `C360_ALLOW_UNVERIFIED_MODEL`. Pause the rollout (`kubectl -n customer360 rollout pause deployment/<d>`), roll back, keep the pod, compare its image digest (`kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[0].imageID}'`) with the signed release, tell security. |
| **C360ServerErrors** | critical | More than 1% of a service's requests answer 5xx for 5 minutes | JSON logs: `kubectl -n customer360 logs -l app.kubernetes.io/name=<d> \| grep '"level": "ERROR"'`. Usually a bad deployment: roll back. BP6 only: a Gemini outage shows as 502/503 on `/resolve` - the evidence route stays up. |
| **C360LatencyAboveSLO** | warning | p95 above 50 ms for 10 minutes | `kubectl -n customer360 top pods`, `get hpa`. BP7: check the startup log for `row index disabled` - without the index every lookup scans the 542,882,377-byte CSV. BP6 `/resolve` includes a live Gemini call and is expected to be slower - check the `route` label before acting. |
| **C360UnauthorisedSpike** | warning | More than one rejected request per second | Find the source in the ingress logs. A client on an expired key: give it the new key (section 5). Unknown sources: block at the ingress. |
| **C360ClientRateLimited** | warning | One client keeps exceeding its per-client limit | `c360_rate_limited_total{client=...}` names it. A runaway job or retry loop: contact the owner. Raise `C360_RATE_LIMIT_RPS` only for planned load. |
| **C360Bp7InterventionShareDrift** | warning | The share of served BP7 decisions that recommend intervention moved more than 15 points from the validated Gate 5 rate (76.84%) for 30 minutes | Not a model fault by itself: BP7 serves precomputed decisions, so the mix follows which complaints are looked up. Check the BP7 self-test (`GET /decide/self-test`), the caller mix (`c360_client_requests_total{service="bp7"}`), and whether a new complaint population is being routed through. If the population really changed, re-run BP7 Gates 2-5 and open a "Model risk finding" issue. |

Request ids: every response carries `X-Request-ID`, every request log line has `request_id`, so one complaint about
one response can be traced across a service's logs. Logs never contain keys, client names, request bodies or feature
values; per-client traffic lives only in `c360_client_requests_total` and `c360_rate_limited_total`.

**Alert destination:** put the webhook address in `deploy/observability/alertmanager/secrets/webhook-url` (Docker
Compose; git-ignored) or the Kubernetes secret `alertmanager-webhook` (key `webhook-url`). Never commit it.

## 2. Release

1. Merge to `main` with every check green (CI, Security, CodeQL).
2. GitHub → Releases → **Draft a new release** → tag `vX.Y.Z` on `main` → **Publish**.
3. The Release workflow builds the 8 images (BP7 with the real LFS CSV), signs each (Sigstore cosign, keyless),
   verifies the signature, attaches SBOM and provenance, scans each, and publishes `customer360-k8s.yaml` and
   `customer360-k8s-staging.yaml` pinned to the 8 image **digests**.

Note: BP1-BP4 images built by CI contain no real model (their bundles are gitignored). For a production release,
build those four on the machine that holds the real bundles, or add the bundles to a private artifact store that
the release job downloads - never ship the synthetic CI fixtures (`scripts/make_ci_fixtures.py`) as a release.

```bash
cosign verify ghcr.io/rnanda19/c360-bp7-decision-engine-service:X.Y.Z \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  --certificate-identity-regexp '^https://github.com/rnanda19/Customer360_Navigator_Enterprise_Suite/.github/workflows/release.yml@refs/tags/v'
```

## 3. Deploy

The Deploy workflow runs after every successful release: **staging → smoke test of all 8 services → production
(manual approval in the GitHub environment "production") → smoke test → automatic rollback on failure**, plus the
BP7 Render demo when configured. Targets without secrets are skipped with a notice. One-time setup:

| Setting | Where |
|---|---|
| `KUBE_CONFIG_STAGING`, `KUBE_CONFIG_PRODUCTION` (base64 kubeconfig) | repository secrets |
| `C360_SMOKE_KEY` (listed in `C360_API_KEYS` as `smoke-test:<key>`) | repository secrets |
| `RENDER_DEPLOY_HOOK_URL` | repository secret (Render → service → Settings → Deploy Hook) |
| `STAGING_URL`, `PRODUCTION_URL` (ingress base; services under `/bp1` ... `/bp7`, `/activation`), `RENDER_URL` | repository variables |
| Required reviewer on environment `production` | Settings → Environments |
| Kyverno + `deploy/k8s/policies/verify-customer360-images.yaml` | each cluster, once |

## 4. Roll back

```bash
kubectl -n customer360 rollout undo deployment/c360-bp7-decision-engine-service
kubectl -n customer360 rollout status deployment/c360-bp7-decision-engine-service
python scripts/smoke_test.py --service bp7 --url https://<host>/bp7 --key <key>
```
To go to a specific release, apply that release's `customer360-k8s.yaml`. Render: Dashboard → service → Events →
**Rollback**.

## 5. Rotate an API key (no downtime)

1. Add the new key next to the old one: `C360_API_KEYS="analyst-ui:OLD,analyst-ui-2027:NEW"` in the secret
   `c360-api-keys`, then `kubectl -n customer360 rollout restart deployment -l app.kubernetes.io/part-of=customer360`.
2. Move the client to the new key; watch `c360_client_requests_total{client="analyst-ui"}` fall to zero.
3. Remove the old entry and restart again. Vault users: `C360_SECRETS_PROVIDER=vault` resolves `C360_API_KEY`
   from Vault (SECRETS_MANAGEMENT.md); named keys still come from the environment.

## 6. Change a model, a decision rule or an artifact

A change is a governed change, never a hot fix:
1. Re-run the problem's gates on the real data (`python orchestration/pipeline_flow.py --only bp3`); thresholds and
   fairness checks stay as they are - they are never lowered to let a model pass.
2. The persistence notebook writes the bundle and its `joblib_sha256`; `save_model_bundle()` also writes the
   `<bundle>.sha256` sidecar the service checks before loading.
3. Re-run the downstream problems that read it (BP6 reads BP1-BP5 Gate 7; BP7 reads BP2-BP4), the suite rollup, then
   `python scripts/build_site.py` and `python mlops/register_model.py` (the alias follows the governance tier).
4. Open a pull request with the verification boxes ticked, and release.

## 7. Monthly monitoring

On the machine that holds the CFPB extract:
```bash
python orchestration/pipeline_flow.py --serve-monitoring    # stays running; gate-6 monitoring notebooks on the 1st
```
Windows alternative: Task Scheduler → Monthly → `python orchestration/pipeline_flow.py --only monitoring`.

## 8. Contacts and ownership

| Role | Owner |
|---|---|
| Service owner, model owner | @rnanda19 (CODEOWNERS) |
| Model risk approval, BP3 CONDITIONAL review | a named human reviewer - never filled in by tooling |
| Security incidents | private advisory: Security → Report a vulnerability |
