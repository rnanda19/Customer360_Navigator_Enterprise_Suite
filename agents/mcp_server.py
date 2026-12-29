"""Model Context Protocol (MCP) server: lets AI agents (Claude, Copilot agents, internal LLM assistants) use
Customer360 Navigator through governed, read-only tools.

The agent never touches a model file or an artifact directly for decisions: the classification, lookup and
evidence tools call the deployed, authenticated FastAPI services (API key, rate limit, input validation,
Prometheus metrics), so every agent request is metered and logged like any other client. The results tools serve
the notebooks' saved, validated outputs through scripts/build_site.py. No tool can change a model, a decision rule
or a governance verdict; BP6's live GenAI /resolve and the Activation Layer's write routes are deliberately NOT
exposed - a human reviewer stays in the loop.

    pip install -r requirements-ops.txt
    python agents/mcp_server.py                       # stdio transport (Claude Desktop, Claude Code, IDE agents)
    python agents/mcp_server.py --http --port 8020    # streamable HTTP at http://127.0.0.1:8020/mcp

Environment: C360_API_KEY (sent as X-API-Key); C360_BP1_URL ... C360_BP7_URL (defaults http://127.0.0.1:8001-8007).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

ROOT = Path(os.environ.get("C360_PROJECT_ROOT", Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402

PORTS = {"bp1": 8001, "bp2": 8002, "bp3": 8003, "bp4": 8004, "bp5": 8005, "bp6": 8006, "bp7": 8007}
TIMEOUT = float(os.environ.get("C360_MCP_TIMEOUT", "10"))
READ_ONLY = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)

mcp = MCPServer(
    "customer360-navigator",
    title="Customer360 Navigator",
    version="1.2.0",
    instructions=(
        "Complaint-intelligence tools for complaint operations, conduct-risk and model-validation teams. Results are "
        "decision support for a human reviewer, never a final decision. BP3 carries a disclosed fairness finding "
        "(adverse impact ratio below 0.80, CONDITIONAL tier): mention it whenever you use an escalation score. "
        "BP5 drivers are associations, never causes. Data is the public CFPB complaint database and Banking77."
    ),
)


def _url(bp: str) -> str:
    return os.environ.get(f"C360_{bp.upper()}_URL", f"http://127.0.0.1:{PORTS[bp]}")


def _call(bp: str, method: str, path: str, body: Any = None, params: dict | None = None) -> Any:
    headers = {"X-API-Key": os.environ.get("C360_API_KEY", "")}
    try:
        r = httpx.request(method, _url(bp) + path, json=body, params=params, headers=headers, timeout=TIMEOUT)
    except httpx.HTTPError as e:
        return {
            "error": f"{bp} service unreachable at {_url(bp)} ({type(e).__name__}) - start it with docker compose up"
        }
    if r.status_code != 200:
        return {"error": f"{bp} service returned HTTP {r.status_code}", "detail": r.text[:500]}
    return r.json()


@mcp.tool(annotations=READ_ONLY)
def classify_intent(texts: list[str]) -> Any:
    """BP1: BANKING77 intent (top 3 with confidence) for 1-100 raw customer messages."""
    return _call("bp1", "POST", "/predict", {"texts": texts})


@mcp.tool(annotations=READ_ONLY)
def classify_friction(items: list[dict[str, str]]) -> Any:
    """BP2: friction-severity class for complaint rows (keys: Product, Sub-product, Issue, Sub-issue, State,
    Submitted via, common_taxonomy_bucket, Company)."""
    return _call("bp2", "POST", "/predict", {"items": items})


@mcp.tool(annotations=READ_ONLY)
def escalation_risk(items: list[dict[str, str]]) -> Any:
    """BP3: probability a complaint needs intervention. CONDITIONAL tier - disclose the fairness finding."""
    return _call("bp3", "POST", "/predict", {"items": items})


@mcp.tool(annotations=READ_ONLY)
def journey_clusters(tier: str | None = None, company: str | None = None, limit: int = 20) -> Any:
    """BP4: issue clusters with their review-priority tier and reason codes (tier HIGH/MEDIUM/LOW/NONE)."""
    params = {k: v for k, v in {"tier": tier, "company": company, "limit": limit}.items() if v is not None}
    return _call("bp4", "GET", "/clusters", params=params)


@mcp.tool(annotations=READ_ONLY)
def root_cause_drivers(outcome: str = "outcome_1_intervention_required") -> Any:
    """BP5: top associated drivers for an outcome (associations, never causes)."""
    return _call("bp5", "GET", f"/report/{outcome}/top-drivers")


@mcp.tool(annotations=READ_ONLY)
def resolution_evidence(source_bp: str | None = None) -> Any:
    """BP6: the real evidence citations every GenAI resolution must cite (no GenAI call is made)."""
    return _call("bp6", "GET", "/evidence", params={"source_bp": source_bp} if source_bp else None)


@mcp.tool(annotations=READ_ONLY)
def decision_for_complaint(complaint_id: int) -> Any:
    """BP7: the governed priority decision, recommended action and reason codes for one CFPB Complaint ID."""
    return _call("bp7", "GET", f"/decide/{complaint_id}")


@mcp.tool(annotations=READ_ONLY)
def service_readiness() -> dict:
    """/ready of every service: whether its verified model or artifact is loaded."""
    out = {}
    for bp in PORTS:
        try:
            r = httpx.get(_url(bp) + "/ready", timeout=TIMEOUT)
            out[bp] = r.json()
        except (httpx.HTTPError, ValueError) as e:
            out[bp] = {"ready": False, "reason": type(e).__name__}
    return out


@mcp.tool(annotations=READ_ONLY)
def headline_results() -> dict:
    """Validated headline metric and governance tier per business problem, from the saved results."""
    r = build_site.results()
    return {
        "generated": r["generated"],
        "business_problems": [
            {
                "bp": bp,
                "name": build_site.BP[bp][1],
                "metric": label,
                "value": value,
                "context": note,
                "tier": r["tiers"][bp],
            }
            for bp, value, label, note in r["bps"]
        ],
    }


@mcp.tool(annotations=READ_ONLY)
def fairness_findings() -> dict:
    """The disparate-impact results: BP3 (flagged) and the BP7 full-population audit."""
    r = build_site.results()
    return {
        "bp3_adverse_impact_ratio": r["air3"],
        "bp3_flagged": r["air3"] < 0.8,
        "bp7_adverse_impact_ratio": r["air7"],
        "bp7_flagged": r["flag7"],
        "four_fifths_floor": 0.8,
        "note": "Monitoring signals for a human reviewer, not a legal-compliance determination.",
    }


@mcp.tool(annotations=READ_ONLY)
def list_reports() -> list[dict]:
    """Every executive rollup file (dashboards, Word, Excel, PowerPoint, Power BI) with its site link."""
    return [
        {"group": g, "title": t, "format": f, "url": f"{build_site.PAGES}/{rel}"}
        for g, t, f, rel in build_site.report_files()
    ]


@mcp.prompt()
def complaint_review(complaint_id: str) -> str:
    """Prompt template: prepare one complaint for a human reviewer."""
    return (
        f"Prepare complaint {complaint_id} for a human reviewer. Use decision_for_complaint, then fairness_findings. "
        "Explain the recommended action from its reason codes in plain language, state the governance tier of every "
        "model you relied on, mention the BP3 fairness finding if escalation contributed, and list what the reviewer "
        "should check next - the reviewer decides, not you."
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Customer360 Navigator MCP server")
    ap.add_argument("--http", action="store_true", help="serve streamable HTTP instead of stdio")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8020)
    a = ap.parse_args()
    if a.http:
        mcp.run(transport="streamable-http", host=a.host, port=a.port)
    else:
        mcp.run()


if __name__ == "__main__":
    main()
