# 0006 - AI agents use read-only tools over the governed APIs; no GenAI write path
**Status:** accepted (2026-12-29)

**Decision.** `agents/mcp_server.py` exposes read-only tools that call the authenticated services (so agent traffic
is keyed, rate-limited and metered) or read saved results. BP6's live `/resolve` and the Activation Layer's write
routes are not exposed: a GenAI recommendation stays `PENDING_HUMAN_REVIEW` and a human acts on it.

**Consequences.** Agents can explain decisions and evidence but cannot create cases, send notifications or change a
model; the server instructions require disclosing the BP3 fairness finding.
