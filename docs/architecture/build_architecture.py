"""Draw docs/architecture/system_architecture.svg (and a 3200-px PNG when Playwright is installed).

The diagram is generated, not hand-drawn: every figure in it is read from the notebooks' saved results through
scripts/build_site.py, so it cannot disagree with the site, the README or the reports.
    python docs/architecture/build_architecture.py
"""

from __future__ import annotations

import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402

W, H = 1600, 1000
AMBER, ORANGE = "#f59e0b", "#fb923c"


def t(x, y, s, size=13, fill="#e5e7eb", weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
        f'text-anchor="{anchor}">{escape(s)}</text>'
    )


def box(x, y, w, h, fill, stroke, dash=False, rx=10):
    d = ' stroke-dasharray="6 5"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"{d}/>'


def card(x, y, w, h, title, lines, fill, stroke, dash=False):
    out = [box(x, y, w, h, fill, stroke, dash), t(x + 12, y + 21, title, 13.5, "#ffffff", 700)]
    for i, ln in enumerate(lines):
        out.append(t(x + 12, y + 39 + i * 15, ln, 11.2, "#d6dbe7"))
    return "".join(out)


def arrow(x1, y1, x2, y2):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#fcd34d" stroke-width="1.8" marker-end="url(#ah)"/>'


def build() -> str:
    r = build_site.results()
    g = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        'font-family="Segoe UI, Inter, Helvetica, Arial, sans-serif">'
        "<title>Customer360 Navigator system architecture</title>"
        '<defs><marker id="ah" markerWidth="9" markerHeight="9" refX="8" refY="4.5" orient="auto">'
        '<path d="M0,0 L9,4.5 L0,9 z" fill="#fcd34d"/></marker>'
        f'<linearGradient id="tg" x1="0" x2="1"><stop offset="0" stop-color="{AMBER}"/>'
        f'<stop offset="1" stop-color="{ORANGE}"/></linearGradient></defs>',
        f'<rect width="{W}" height="{H}" fill="#0b1220"/>',
        '<text x="40" y="52" font-size="30" font-weight="800" fill="url(#tg)">Customer360 Navigator - system architecture</text>',
        t(
            40,
            78,
            "Complaint, friction and journey intelligence from public complaint data to governed, observable, "
            "agent-ready services. Solid = built and tested here; dashed = production target state.",
            14,
            "#a9b2c8",
        ),
    ]
    for x, h in [
        (40, "1 · SOURCE"),
        (250, "2 · EIGHT BUSINESS PROBLEMS (GATES 1-7)"),
        (900, "3 · GOVERN"),
        (1110, "4 · SERVING (8 CONTAINERS)"),
        (1380, "5 · CONSUMPTION"),
    ]:
        g.append(t(x, 118, h, 12, "#fcd34d", 700))
    g.append(
        card(
            40,
            132,
            190,
            104,
            "CFPB complaints",
            ["Consumer Complaint Database", f"{r['rows']:,} real rows", "15 structured fields"],
            "#2a1d08",
            AMBER,
        )
    )
    g.append(
        card(
            40,
            250,
            190,
            90,
            "Banking77",
            [f"{r['b77']:,} labelled messages", "77 intent classes"],
            "#2a1d08",
            AMBER,
        )
    )
    g.append(
        card(
            40,
            354,
            190,
            76,
            "Bank CRM / case data",
            ["live complaints (target)"],
            "#111a2e",
            "#64748b",
            dash=True,
        )
    )
    # business problems 2 x 4
    for i, (bp, value, label, _note) in enumerate(r["bps"]):
        x = 250 + (i % 2) * 318
        y = 132 + (i // 2) * 80
        tier = r["tiers"][bp]
        stroke = "#f87171" if tier.startswith("CONDITIONAL") else (ORANGE if i % 2 else AMBER)
        g.append(
            card(
                x,
                y,
                306,
                70,
                f"{bp.upper()} · {build_site.BP[bp][1]}",
                [
                    f"{label}: {value}",
                    tier.replace(
                        "Recommended for Decision-Support Use, With Monitoring",
                        "DECISION-SUPPORT USE, WITH MONITORING",
                    ),
                ],
                "#241a0b",
                stroke,
            )
        )
    # govern
    gov = [
        ("6-gate cycle", ["business → data → model →", "validation → decision → ops"]),
        ("Readiness verdicts", ["re-hash artifacts, reload", "models, re-run tests"]),
        ("Fairness audits", [f"BP3 AIR {r['air3']:.3f} flagged", f"BP7 AIR {r['air7']:.3f} not flagged"]),
        ("MLflow registry", ["alias follows the verdict"]),
    ]
    for i, (a, ls) in enumerate(gov):
        g.append(card(900, 132 + i * 80, 196, 70, a, ls, "#1f1508", ORANGE))
    # serving
    g.append(box(1110, 132, 256, 310, "#20170a", AMBER))
    g.append(t(1124, 154, "Kubernetes · Ingress · TLS", 12.5, "#ffffff", 600))
    g.append(t(1124, 170, "HPA · NetworkPolicy · PDB · Kyverno", 11, "#fde68a"))
    svc = [
        ("bp1-3 /predict", "intent · friction · escalation"),
        ("bp4 /clusters", "journey review priority"),
        ("bp5 /report", "root-cause associations"),
        ("bp6 /resolve /evidence", "Gemini, human-gated"),
        ("bp7 /decide", f"{r['rows']:,} precomputed decisions"),
        ("activation /activation/*", "SIMULATED adapters"),
    ]
    for i, (a, b) in enumerate(svc):
        y = 182 + i * 42
        g.append(box(1124, y, 228, 36, "#2d200b", "#fbbf24", rx=8))
        g.append(t(1134, y + 15, a, 12, "#ffffff", 600))
        g.append(t(1134, y + 29, b, 10.5, "#fde68a"))
    cons = [
        ("Executive rollups", ["dashboards · Office files"], False),
        ("Power BI", ["BP8 Gold tables"], False),
        ("AI agents", ["MCP read-only tools"], False),
        ("Complaint analysts", ["queue + reason codes"], False),
        ("Case/CRM systems", ["real adapters (target)"], True),
    ]
    for i, (a, ls, dash) in enumerate(cons):
        g.append(
            card(
                1380,
                132 + i * 62,
                190,
                54,
                a,
                ls,
                "#2a1d08" if not dash else "#1c1a12",
                ORANGE if not dash else "#8a7a3a",
                dash,
            )
        )
    g += [
        arrow(230, 190, 248, 190),
        arrow(230, 296, 248, 296),
        arrow(880, 290, 898, 290),
        arrow(1096, 290, 1108, 290),
        arrow(1366, 290, 1378, 290),
    ]
    g.append(
        t(
            250,
            470,
            "Each problem reads earlier gates' saved artifacts and fails loudly if one is missing; BP6 cites BP1-BP5's "
            "Gate 7 evidence, BP7 combines BP2, BP3 and BP4.",
            12,
            "#a9b2c8",
        )
    )
    g.append(t(40, 520, "6 · CROSS-CUTTING CONTROLS (ALL LAYERS)", 12, "#fcd34d", 700))
    ctr = [
        (
            "Model risk governance",
            AMBER,
            [
                "SR 11-7 style gates per problem",
                "ECOA / Reg B disparate-impact checks",
                "UDAAP language check (BP5, BP6)",
                "MLflow alias follows governance",
                "model card per problem",
            ],
            "dashed target: independent validation",
        ),
        (
            "CI/CD · DevSecOps",
            ORANGE,
            [
                "lint · mypy · tests on 3.11 and 3.12",
                f"notebook syntax ({r['notebooks']} files)",
                "CodeQL · Trivy · pip-audit · gitleaks · SBOM",
                "k6 load test · ZAP scan per service",
                "signed images · staged deploy · rollback",
            ],
            "built: Prefect flow over the gate notebooks",
        ),
        (
            "Monitoring & observability",
            "#fbbf24",
            [
                "/ready gates traffic on verified artifacts",
                "BP7 decision-mix drift alert",
                "p95 latency vs 50 ms per service",
                "8 alert rules → Alertmanager · runbook",
                "JSON logs · request ids · Grafana",
            ],
            "built: promtool unit tests for every rule",
        ),
        (
            "Security & privacy",
            "#fdba74",
            [
                "model SHA-256 checked before unpickling",
                "named rotatable keys · rate limit",
                "non-root 10001 · read-only · drop ALL",
                "PII screening before any GenAI call",
                "no keys or client names in logs",
            ],
            "dashed target: OAuth 2.0 · managed vault",
        ),
    ]
    for i, (title, col, lines, foot) in enumerate(ctr):
        x = 40 + i * 385
        g.append(box(x, 534, 370, 172, "#111a2e", "#2a3550"))
        g.append(f'<rect x="{x}" y="534" width="5" height="172" fill="{col}"/>')
        g.append(t(x + 18, 560, title, 15, "#ffffff", 700))
        for j, ln in enumerate(lines):
            g.append(t(x + 18, 584 + j * 19, "• " + ln, 12.2, "#d6dbe7"))
        g.append(t(x + 18, 696, foot, 10.5, "#9aa3b8"))
    g.append(box(40, 728, 1520, 78, "#0f172a", "#1e293b"))
    g.append(t(60, 752, "TECHNOLOGY STACK", 11.5, "#a9b2c8", 700))
    chips = [
        "Python",
        "Polars · DuckDB",
        "scikit-learn · XGBoost",
        "SHAP",
        "Google Gemini",
        "FastAPI",
        "Docker · Kubernetes",
        "Prometheus · Grafana",
        "MLflow · Prefect",
        "MCP agents",
        "Power BI",
        "GitHub Actions",
    ]
    widths = [len(c) * 6.3 + 20 for c in chips]
    gap = (1480 - sum(widths)) / (len(chips) - 1)
    x = 60.0
    for c, w in zip(chips, widths):
        g.append(f'<rect x="{x:.0f}" y="764" width="{w:.0f}" height="28" rx="14" fill="#2a2010"/>')
        g.append(t(round(x + w / 2), 782, c, 12, "#fde68a", 400, "middle"))
        x += w + gap
    g.append(box(40, 826, 34, 16, "#241a0b", AMBER, rx=4))
    g.append(t(82, 839, "built and tested in this repository", 12, "#d6dbe7"))
    g.append(box(330, 826, 34, 16, "#111a2e", "#64748b", dash=True, rx=4))
    g.append(t(372, 839, "production target state (not in this repository)", 12, "#d6dbe7"))
    abbr = [
        "CFPB Consumer Financial Protection Bureau · AIR adverse impact ratio · ECOA Equal Credit Opportunity Act · Reg B "
        "Regulation B · UDAAP unfair, deceptive or abusive acts or practices",
        "SR 11-7 US Federal Reserve model risk guidance · PR-AUC area under the precision-recall curve · ROC-AUC area under "
        "the receiver operating characteristic curve · PII personally identifiable information",
        "HPA Horizontal Pod Autoscaler · PDB PodDisruptionBudget · MCP Model Context Protocol · SBOM software bill of "
        "materials · TLS Transport Layer Security · OAuth Open Authorization · CRM customer relationship management",
    ]
    for i, ln in enumerate(abbr):
        g.append(t(40, 880 + i * 18, ln, 11, "#9aa3b8"))
    g.append(
        t(
            40,
            950,
            "Public research data (CFPB complaints, Banking77) - not any institution's live data. Outputs are decision "
            "support for human reviewers; GenAI answers are never auto-applied.",
            11.5,
            "#9aa3b8",
        )
    )
    g.append("</svg>")
    return "".join(g)


def main() -> None:
    svg = build()
    (OUT / "system_architecture.svg").write_text(svg, encoding="utf-8")
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=2)
            pg.set_content(f"<html><body style='margin:0;background:#0b1220'>{svg}</body></html>")
            pg.locator("svg").screenshot(path=str(OUT / "system_architecture.png"))
            b.close()
    except ImportError:
        print("Playwright not installed - SVG written, PNG skipped")
    print("written", OUT / "system_architecture.svg")


if __name__ == "__main__":
    main()
