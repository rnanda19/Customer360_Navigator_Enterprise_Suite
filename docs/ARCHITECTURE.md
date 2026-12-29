# Customer360 Navigator - architecture

Generated diagram (figures read from saved results): [architecture/system_architecture.svg](architecture/system_architecture.svg)
· [zoomable view](https://rnanda19.github.io/Customer360_Navigator_Enterprise_Suite/architecture.html).
Per-problem detail: [architecture/README.md](architecture/README.md). Decisions: [adr/](adr/README.md). Operations: [RUNBOOK.md](RUNBOOK.md).

**Built vs target.** Everything below marked *built* exists and is tested in this repository. *Target* items are the
production shape an institution would add; they are not claimed as delivered.

## C4 level 1 - system context

```mermaid
flowchart LR
  analyst([Complaint analyst / reviewer])
  exec([Executive, product owner])
  agent([AI agent via MCP])
  cfpb[(CFPB Consumer Complaint Database - public)]
  b77[(Banking77 - public)]
  crm[(Bank CRM / case system - target)]
  gemini[[Google Gemini API]]
  c360[Customer360 Navigator]
  cfpb --> c360
  b77 --> c360
  c360 -- grounded prompts, PII-screened --> gemini
  analyst -- decisions, reason codes, evidence --> c360
  exec -- dashboards, Power BI --> c360
  agent -- read-only tools --> c360
  c360 -. simulated adapters today .-> crm
```

## C4 level 2 - containers

```mermaid
flowchart TB
  subgraph build[Gate notebooks - built]
    nb[63 gate notebooks: BP1-BP8, gates 1-7] --> art[(saved artifacts: JSON / CSV / Parquet)]
    nb --> models[(BP1-BP3 bundles + BP4 index - gitignored, SHA-256 fingerprinted)]
  end
  subgraph serve[Serving - built: one container each, Kubernetes]
    bp1[BP1 intent /predict]
    bp2[BP2 friction /predict]
    bp3[BP3 escalation /predict]
    bp4[BP4 journeys /clusters]
    bp5[BP5 drivers /report]
    bp6[BP6 resolution /resolve /evidence]
    bp7[BP7 decision engine /decide]
    act[Activation Layer - SIMULATED]
  end
  subgraph ops[Operate - built]
    prom[Prometheus + 8 alert rules] --> am[Alertmanager] --> oncall([on-call webhook])
    graf[Grafana]
    mlf[MLflow registry]
    pf[Prefect flow]
    mcp[MCP server]
  end
  models --> bp1 & bp2 & bp3 & bp4
  art --> bp5 & bp6 & bp7
  bp7 --> act
  serve -- /metrics --> prom --> graf
  art --> mlf
  pf --> nb
  mcp --> serve
  art --> site[GitHub Pages site + README results]
```

## C4 level 3 - inside one service

```mermaid
flowchart LR
  req[HTTPS request] --> ing[Ingress: TLS, 100 rps] --> gw[platform gateway: X-Request-ID, security headers, metrics, JSON log]
  gw --> auth[require_api_key: named keys, constant-time, per-client token bucket]
  auth -->|401 / 429 / 503| out[response]
  auth --> route[route handler: validation, batch limits]
  route --> handle[artifact handle: loaded at startup, SHA-256 verified, public reason on failure]
  handle --> out
  gw -.-> ready[/ready: 200 only when verified/]
```

## Controls by layer

| Layer | Built here | Target state |
|---|---|---|
| Data | Public CFPB + Banking77, profiled (01), PII screening before GenAI (BP6) | Institution's complaint feed with data contracts |
| Models | Six-gate cycle per problem; fairness checks carried downstream; readiness verdicts re-hash artifacts | Independent model validation sign-off |
| Serving | 8 FastAPI containers, verified artifacts, named keys, rate limits, headers, `/ready` | OAuth 2.0 / mTLS, managed secrets vault |
| Platform | Compose stack; Kubernetes base/staging/production; restricted PSS; NetworkPolicy; HPA; PDB; Kyverno | Multi-region, service mesh |
| Delivery | CI (lint, types, tests 3.11/3.12, containers, k6), Security (pip-audit, Trivy, gitleaks, SBOM, ZAP), signed releases, staged deploy with rollback | Change-advisory-board integration |
| Observability | `c360_*` metrics, 8 tested alert rules, Grafana, RUNBOOK | Central log store, SLO burn-rate alerts |

## Known boundaries (disclosed)
- BP1-BP4 real artifacts are gitignored; CI exercises those containers with labelled synthetic fixtures (ADR 0007).
- The Activation Layer contacts no real system.
- BP6 `/resolve` calls Gemini live; it is not load-tested (the read-only `/evidence` route is).
