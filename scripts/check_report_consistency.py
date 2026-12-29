"""Cross-format consistency check: every business problem and the suite roll-up must show the same headline numbers
in every format - saved results (the single source of truth), HTML dashboards, Word, Excel, PowerPoint, model cards,
README and the GitHub Pages site.

For each BP the headline KPIs are read from the notebooks' saved results (notebooks/**/artifacts/*.json|csv). Then
the text of every report is extracted (DOCX via python-docx, PPTX via python-pptx incl. tables and chart values,
XLSX via openpyxl cell values, HTML visible text plus inline data, Markdown as text) and, per KPI:

  MATCH     the value appears formatted the way the reports format it (0.8224, 82.24%, 37,160, 29.5x ...)
  CONFLICT  the KPI's own headline label is followed by a DIFFERENT number - two answers for one figure
  MISSING   the format does not state this KPI (reported; fails only for a headline KPI in a format that must carry it)
  n/a       the format does not exist for this BP (e.g. BP2/BP3 have no workbook, BP8 has no rollup files)

Labels are matched with each KPI's headline phrasing only (e.g. "held-out test PR-AUC"), so a benchmark table that
lists other candidates' PR-AUC values is not a conflict. The suite roll-up's per-BP figures are checked against each
BP's own results the same way.

    python scripts/check_report_consistency.py            # writes reports/consistency_report.md, exit 1 on CONFLICT
    python scripts/check_report_consistency.py --stdout   # also print the table
Needs python-docx, python-pptx, openpyxl (all in requirements.txt).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks"
OUT = ROOT / "reports" / "consistency_report.md"
BP_DIRS = {
    "bp1": "bp1_customer_intent_classification",
    "bp2": "bp2_customer_friction_classification",
    "bp3": "bp3_complaint_escalation_prediction",
    "bp4": "bp4_customer_journey_analytics",
    "bp5": "bp5_root_cause_driver_analytics",
    "bp6": "bp6_genai_resolution_assistant",
    "bp7": "bp7_customer_navigator_decision_engine",
    "bp8": "bp8_executive_product_analytics",
}
FORMATS = (
    "dashboard",
    "report",
    "workbook",
    "deck",
    "model_card",
    "readme",
    "site",
    "pack_html",
    "pack_pdf",
    "pack_word",
    "pack_excel",
    "pack_pptx",
    "pack_powerbi",
)
# The executive report pack (scripts/build_report_pack.py): one feed per BP -> six formats (section 12).
PACK = (
    ("pack_html", "html", "html"),
    ("pack_pdf", "pdf", "pdf"),
    ("pack_word", "word", "docx"),
    ("pack_excel", "excel", "xlsx"),
    ("pack_pptx", "powerpoint", "pptx"),
)
PACK_FORMATS = tuple(k for k, _, _ in PACK) + ("pack_powerbi",)
NUM = r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)"


# ------------------------------------------------------------------------------------------------ text extraction
class _Text(HTMLParser):
    """Visible text plus inline script data. An embedded chart library (e.g. the 1 MB ECharts bundle in the report
    pack: a large script that starts like minified library code) is dropped, so digits inside library code can
    never count as a MATCH."""

    LIBRARY_SIZE = 200_000

    def __init__(self) -> None:
        super().__init__()
        self.out: list[str] = []
        self._skip = 0
        self._script: list[str] | None = None

    def handle_starttag(self, tag, attrs):  # noqa: ANN001
        if tag == "style":
            self._skip += 1
        if tag == "script":
            self._script = []

    def handle_endtag(self, tag):  # noqa: ANN001
        if tag == "style":
            self._skip -= 1
        if tag == "script" and self._script is not None:
            body = "".join(self._script)
            if len(body) < self.LIBRARY_SIZE or not body.lstrip().startswith(
                ("!function", "/*!", "(function")
            ):
                self.out.append(body)
            self._script = None

    def handle_data(self, data):  # noqa: ANN001
        if self._script is not None:
            self._script.append(data)
        elif not self._skip:
            self.out.append(data)


def extract_text(path: Path) -> str:
    """Visible text of one report (HTML keeps inline script data: the dashboards render their KPI cards from it)."""
    suffix = path.suffix.lower()
    if suffix == ".html":
        parser = _Text()
        parser.feed(path.read_text(encoding="utf-8", errors="ignore"))
        return " ".join(parser.out)
    if suffix == ".pdf":
        from pypdf import PdfReader

        return "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
    if suffix == ".docx":
        import docx

        d = docx.Document(str(path))
        parts = [p.text for p in d.paragraphs]
        for table in d.tables:
            for row in table.rows:
                parts += [c.text for c in row.cells]
        return "\n".join(parts)
    if suffix == ".pptx":
        from pptx import Presentation

        parts = []
        for slide in Presentation(str(path)).slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    parts.append(shape.text_frame.text)
                if getattr(shape, "has_table", False) and shape.has_table:
                    for row in shape.table.rows:
                        parts += [c.text for c in row.cells]
                if getattr(shape, "has_chart", False) and shape.has_chart:
                    for plot in shape.chart.plots:
                        for series in plot.series:
                            parts += [str(v) for v in series.values]
        return "\n".join(parts)
    if suffix == ".xlsx":
        import openpyxl

        wb = openpyxl.load_workbook(str(path), data_only=True, read_only=True)
        parts = []
        for ws in wb.worksheets:
            for row in ws.iter_rows(values_only=True):
                parts += [str(v) for v in row if v is not None]
        return "\n".join(parts)
    return path.read_text(encoding="utf-8", errors="ignore")


# ------------------------------------------------------------------------------------------------ KPIs
@dataclass
class KPI:
    bp: str
    name: str
    value: float
    source: str  # artifact file and key the value is read from
    label: str  # regex of the KPI's own headline phrasing; the next number after it must equal the value
    kind: str = "ratio"  # ratio (0-1, may be shown as %), count, multiple
    headline: bool = False
    required_in: tuple[str, ...] = ()  # formats that must state a headline KPI
    decimals: tuple[int, ...] = (3, 4)


def _j(bp: str, name: str) -> Any:
    folder = BP_DIRS.get(bp, bp)
    return json.loads((NB / folder / "artifacts" / name).read_text(encoding="utf-8"))


def kpis() -> list[KPI]:
    bp1r = _j("bp1", "gate3_champion_test_classification_report.json")
    bp1v = _j("bp1", "gate4_statistical_validation.json")
    bp2r = _j("bp2", "gate3_champion_test_classification_report.json")
    bp3v = _j("bp3", "gate4_statistical_validation.json")
    bp4d = _j("bp4", "gate5_decision_layer_summary.json")
    with (NB / BP_DIRS["bp4"] / "artifacts/gate3_benchmark_results.csv").open(encoding="utf-8") as fh:
        bench = {r["candidate"]: r for r in csv.DictReader(fh)}
    champ = next(r for r in bench.values() if r["is_champion"] == "True")
    speedup = float(bench["pandas_groupby"]["min_seconds"]) / float(champ["min_seconds"])
    bp5p = _j("bp5", "gate3_champion_held_out_performance.json")
    bp6r = _j("bp6", "gate3_retrieval_strategy_inventory_entry.json")
    bp6p = _j("bp6", "gate2_pii_screening_report.json")
    bp7s = _j("bp7", "gate5_decision_layer_summary.json")
    core = ("dashboard", "report", "deck") + PACK_FORMATS
    return [
        KPI(
            "bp1",
            "test accuracy",
            bp1r["accuracy"],
            "bp1 gate3_champion_test_classification_report.json: accuracy",
            r"(?:test|overall|held-out)[ -]+(?:set )?accuracy",
            headline=True,
            required_in=core,
        ),
        KPI(
            "bp1",
            "ROC-AUC (OvR macro)",
            bp1v["roc_auc_ovr_macro"],
            "bp1 gate4_statistical_validation.json: roc_auc_ovr_macro",
            r"ROC[- ]AUC(?: \(?OvR[^)]{0,12}\)?)?",
            required_in=core,
        ),
        KPI(
            "bp2",
            "test F1-macro",
            bp2r["macro avg"]["f1-score"],
            "bp2 gate3_champion_test_classification_report.json: macro avg f1-score",
            r"(?:test|held-out)[ -]+(?:set )?F1[- ]macro",
            headline=True,
            required_in=core,
        ),
        KPI(
            "bp3",
            "held-out test PR-AUC",
            bp3v["held_out_test_pr_auc_point_estimate"],
            "bp3 gate4_statistical_validation.json: held_out_test_pr_auc_point_estimate",
            r"[Hh]eld-out test PR-AUC",
            headline=True,
            required_in=core,
        ),
        KPI(
            "bp3",
            "held-out test recall",
            bp3v["held_out_test_recall_default_threshold"],
            "bp3 gate4_statistical_validation.json: held_out_test_recall_default_threshold",
            r"[Hh]eld-out test recall",
            required_in=core,
        ),
        KPI(
            "bp3",
            "adverse impact ratio (Tags)",
            bp3v["adverse_impact_ratio_tags"],
            "bp3 gate4_statistical_validation.json: adverse_impact_ratio_tags",
            r"[Aa]dverse[- ]impact ratio(?: \(Tags\))?",
            headline=True,
            required_in=core,
            decimals=(3,),
        ),
        KPI(
            "bp4",
            "issue clusters",
            bp4d["n_clusters"],
            "bp4 gate5_decision_layer_summary.json: n_clusters",
            r"(?:total (?:real )?issue clusters|issue clusters (?:total|scored))",
            kind="count",
            headline=True,
            required_in=core,
        ),
        KPI(
            "bp4",
            "speedup vs pandas",
            speedup,
            "bp4 gate3_benchmark_results.csv: pandas min_seconds / champion min_seconds",
            r"speed-?up(?: of| vs\.? pandas)?",
            kind="multiple",
            required_in=core,
            decimals=(1,),
        ),
        KPI(
            "bp5",
            "held-out ROC-AUC (outcome 1)",
            bp5p["outcome_1_intervention_required"]["held_out_roc_auc"],
            "bp5 gate3_champion_held_out_performance.json: outcome_1 held_out_roc_auc",
            r"outcome[ _]1[^.\n]{0,60}?ROC[- ]AUC",
            headline=True,
            required_in=core,
        ),
        KPI(
            "bp5",
            "held-out ROC-AUC (outcome 2)",
            bp5p["outcome_2_timely_response_failure"]["held_out_roc_auc"],
            "bp5 gate3_champion_held_out_performance.json: outcome_2 held_out_roc_auc",
            r"outcome[ _]2[^.\n]{0,60}?ROC[- ]AUC",
        ),
        KPI(
            "bp6",
            "retrieval coverage",
            bp6r["champion_coverage"],
            "bp6 gate3_retrieval_strategy_inventory_entry.json: champion_coverage",
            r"retrieval coverage",
            headline=True,
            required_in=core,
            decimals=(3,),
        ),
        KPI(
            "bp6",
            "PII rows screened",
            bp6p["n_rows_screened"],
            "bp6 gate2_pii_screening_report.json: n_rows_screened",
            r"(?:rows )?screened(?: rows)?",
            kind="count",
        ),
        KPI(
            "bp7",
            "adverse impact ratio",
            bp7s["disparate_impact_audit"]["adverse_impact_ratio"],
            "bp7 gate5_decision_layer_summary.json: disparate_impact_audit.adverse_impact_ratio",
            r"[Aa]dverse[- ]impact ratio",
            headline=True,
            required_in=core,
            decimals=(3, 6),
        ),
        KPI(
            "bp7",
            "intervention flag rate",
            bp7s["champion_stats"]["intervention_flag_rate"],
            "bp7 gate5_decision_layer_summary.json: champion_stats.intervention_flag_rate",
            r"intervention[- ]flag rate",
            required_in=core,
            decimals=(4, 6),
        ),
        KPI(
            "bp7",
            "decision records",
            bp7s["live_row_count"],
            "bp7 gate5_decision_layer_summary.json: live_row_count",
            r"(?:full-population )?decision records",
            kind="count",
            headline=True,
            required_in=core,
        ),
        KPI(
            "bp8",
            "Gold Parquet tables",
            float(len(list((ROOT / "powerbi/gold_tables").glob("*.parquet")))),
            "powerbi/gold_tables/*.parquet (file count)",
            r"Gold (?:Parquet )?tables",
            kind="count",
        ),
    ]


# ------------------------------------------------------------------------------------------------ matching
TOKEN = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(%?)(?=x\b|×|[^\w]|$)")
SEP = r"(?:\*\*)?[ \t]*(?::|=|\bof\b|\bwas\b|\bis\b)?[ \t]*(?:\*\*)?[ \t]*"
BP_MARK = re.compile(r"\bBP([1-8])\b")


def equals(k: KPI, raw: str, pct: str = "") -> bool:
    """True when a number in a report is the KPI value at the precision the report printed it."""
    s = raw.replace(",", "")
    try:
        x = float(s)
    except ValueError:
        return False
    d = len(s.split(".")[1]) if "." in s else 0
    if k.kind == "count":
        return not pct and "." not in s and int(x) == int(k.value)
    if k.kind == "multiple":
        return not pct and d >= 1 and abs(round(k.value, d) - x) < 10 ** (-d) / 2 + 1e-12
    if pct:  # ratio printed as a percentage
        return d >= 1 and abs(round(k.value * 100, d) - x) < 10 ** (-d) / 2 + 1e-12
    return d >= 2 and abs(round(k.value, d) - x) < 10 ** (-d) / 2 + 1e-12


def comparable(k: KPI, raw: str, pct: str) -> bool:
    """Whether a number in the KPI's label position is of the KPI's kind (a ratio is printed with decimals or %)."""
    if k.kind == "ratio":
        return bool(pct) or "." in raw
    if k.kind == "multiple":
        return "." in raw and not pct
    return not pct and "." not in raw


def scope(text: str, bp: str, own: bool) -> str:
    """Only the parts of a text about this BP.
    own=True (the BP's own reports): drop the sentences that cite another BP and not this one (e.g. BP7's report
    quoting BP3's adverse impact ratio for comparison).
    own=False (README, site, suite roll-up): a chunk belongs to the last BP code mentioned before it."""
    if own:
        keep = []
        for sentence in re.split(r"(?<=[.!?])\s+|\n", text):
            codes = {f"bp{c}" for c in BP_MARK.findall(sentence)}
            if not codes or bp in codes:
                keep.append(sentence)
        return "\n".join(keep)
    # a range ("BP1-BP7", "BP1 through BP7") or a suite-wide line belongs to no single BP
    text = re.sub(r"\bBP[1-8]\s*(?:-|–|through|to|and)\s*BP[1-8]\b", "BPALL", text)
    pieces, last, cur = [], 0, None
    window = 500  # a BP's statement sits right after its code; tables that follow (e.g. a tier distribution) do not
    for m in re.finditer(r"\bBP([1-8]|ALL)\b", text):
        if cur == bp:
            pieces.append(text[last : min(m.start(), last + window)])
        last, cur = m.start(), (f"bp{m.group(1)}" if m.group(1) != "ALL" else None)
    if cur == bp:
        pieces.append(text[last : last + window])
    return "\n".join(pieces)


def classify(k: KPI, text: str) -> tuple[str, list[str]]:
    present = any(equals(k, m.group(1), m.group(2)) for m in TOKEN.finditer(text))
    conflicts = []
    patterns = [k.label + SEP + r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)(%?)(?![\w%]|\.\d)"]
    for pat in patterns:
        for m in re.finditer(pat, text):
            raw, pct = m.group(m.lastindex - 1), m.group(m.lastindex)
            if comparable(k, raw, pct) and not equals(k, raw, pct):
                conflicts.append(text[max(0, m.start() - 25) : m.end() + 15].replace("\n", " "))
    if conflicts:
        return "CONFLICT", conflicts
    return ("MATCH" if present else "MISSING"), []


@dataclass
class Cell:
    status: str
    detail: list[str] = field(default_factory=list)


def files_for(bp: str) -> dict[str, Optional[Path]]:
    folder = BP_DIRS[bp]
    base = ROOT / "reports" / folder / "executive_rollup"
    out: dict[str, Optional[Path]] = {}
    for fmt, suffix in (
        ("dashboard", "dashboard.html"),
        ("report", "report.docx"),
        ("workbook", "workbook.xlsx"),
        ("deck", "deck.pptx"),
    ):
        p = base / f"{bp}_executive_rollup_{suffix}"
        out[fmt] = p if p.exists() else None
    for fmt, sub, ext in PACK:
        p = ROOT / "reports" / folder / sub / f"{bp.upper()}_Executive_Report.{ext}"
        out[fmt] = p if p.exists() else None
    p = ROOT / "reports" / folder / "powerbi" / "data" / f"{bp.upper()}_kpis.csv"
    out["pack_powerbi"] = p if p.exists() else None
    card = ROOT / "reports" / folder / "MODEL_CARD.md"
    out["model_card"] = card if card.exists() else None
    out["readme"] = ROOT / "README.md"
    out["site"] = ROOT / "index.html"
    return out


def suite_files() -> dict[str, Path]:
    base = ROOT / "reports/00_suite_executive_rollup"
    roll = ROOT / "99_Executive_Rollup" / "reports"
    pack = {fmt: roll / sub / f"ROLLUP_Executive_Report.{ext}" for fmt, sub, ext in PACK}
    pack["pack_powerbi"] = roll / "powerbi" / "data" / "ROLLUP_kpis.csv"
    return {
        fmt: base / f"00_suite_executive_rollup_{s}"
        for fmt, s in (
            ("dashboard", "dashboard.html"),
            ("report", "report.docx"),
            ("pdf", "report.pdf"),
            ("workbook", "workbook.xlsx"),
            ("deck", "deck.pptx"),
        )
        if (base / f"00_suite_executive_rollup_{s}").exists()
    } | {k: v for k, v in pack.items() if v.exists()}


@dataclass
class Fact:
    """A roll-up statement that must equal each BP's own saved result."""

    bp: str
    name: str
    expected: str
    pattern: str  # regex with one group capturing what the roll-up says


TIER_RE = (
    r"(RECOMMENDED FOR PRODUCTION|CONDITIONAL - GOVERNANCE REVIEW REQUIRED|"
    r"Recommended for Decision-Support Use, With Monitoring|NOT RECOMMENDED FOR PRODUCTION[^\n]*)"
)


def suite_facts() -> list[Fact]:
    sys.path.insert(0, str(ROOT / "src"))
    from reporting import suite_rollup_helpers as srh

    tiers = {}
    champs = {}
    for bp in ("bp1", "bp2"):  # no tier key in their manifests: the suite's own documented derivation rule
        g6 = srh.load_gate6_governance_block(ROOT / "configs" / f"{BP_DIRS[bp]}.yaml")
        tiers[bp] = srh.derive_bp1_bp2_tier(g6.get("pytest_all_passed"), g6.get("notebook_syntax_all_passed"))
    for bp in ("bp1", "bp2", "bp3", "bp4", "bp5", "bp6", "bp7"):
        m = _j(bp, "executive_rollup_manifest.json")
        tier = m.get("production_recommendation_tier") or m.get("recommended_for_production_tier")
        if tier:
            tiers.setdefault(bp, tier)
        if m.get("champion_model"):
            champs[bp] = m["champion_model"]
    suite = _j("00_suite_executive_rollup", "suite_executive_rollup_manifest.json")
    gold = _j("bp8", "gate2_gold_table_manifest.json")
    facts = [Fact(bp, "tier", t, TIER_RE) for bp, t in tiers.items()]
    facts += [Fact(bp, "champion", c, "") for bp, c in champs.items()]
    n_rec = sum(1 for t in tiers.values() if t == "RECOMMENDED FOR PRODUCTION")
    facts += [
        Fact("suite", "recommended for production", str(n_rec), r"Recommended for production:?\s*(\d+)"),
        Fact(
            "suite",
            "decision records",
            f"{suite['total_decision_or_gold_records_across_suite']:,}",
            r"Total decision/gold records:?\s*([\d,]+)",
        ),
        Fact(
            "bp8",
            "Gate 2 Gold tables written",
            str(len(gold["gold_tables_written"])),
            r"(\w+) Gold tables written",
        ),
    ]
    return facts


def run() -> tuple[list[tuple[KPI, str, Cell]], list[tuple[KPI, str, Cell]]]:
    cache: dict[Path, str] = {}

    def text(p: Path) -> str:
        if p not in cache:
            cache[p] = extract_text(p)
        return cache[p]

    rows, suite = [], []
    for k in kpis():
        for fmt, path in files_for(k.bp).items():
            if path is None:
                rows.append((k, fmt, Cell("n/a")))
                continue
            t = scope(text(path), k.bp, own=fmt not in ("readme", "site"))
            status, detail = classify(k, t)
            if fmt in ("readme", "site") and status == "MISSING" and not k.headline:
                status = "n/a"
            rows.append((k, fmt, Cell(status, detail)))
        if k.headline and k.name == "decision records":  # the only BP metric the roll-up itself reports
            for fmt, path in suite_files().items():
                status, detail = classify(k, scope(text(path), k.bp, own=False))
                suite.append((k, fmt, Cell(status, detail)))
    for f in suite_facts():
        for fmt, path in suite_files().items():
            body = text(path)
            if f.name in ("tier", "champion"):
                chunk = scope(body, f.bp, own=False)
                if f.name == "champion":
                    said = (
                        [f.expected]
                        if re.search(r"(?<![\w])" + re.escape(f.expected) + r"(?![\w])", chunk)
                        else []
                    )
                else:
                    said = sorted({m.group(1).strip() for m in re.finditer(f.pattern, chunk)})
            else:
                said = [m.group(1).strip() for m in re.finditer(f.pattern, body)]
            if not said:
                cell = Cell("MISSING")
            elif all(x == f.expected for x in said):
                cell = Cell("MATCH")
            else:
                cell = Cell(
                    "CONFLICT", [f"says {x!r}, own result {f.expected!r}" for x in said if x != f.expected]
                )
            suite.append((KPI(f.bp, f.name, 0.0, "", "", kind="fact"), fmt, cell))
    return rows, suite


def failures(rows, suite) -> list[str]:
    bad = []
    for k, fmt, c in rows + suite:
        if c.status == "CONFLICT":
            bad.append(f"CONFLICT {k.bp} {k.name} in {fmt}: {c.detail[:2]}")
    for k, fmt, c in rows:
        if c.status == "MISSING" and k.headline and fmt in k.required_in:
            bad.append(f"MISSING headline {k.bp} {k.name} in {fmt}")
    return bad


def render(rows, suite) -> str:
    lines = [
        "# Cross-format consistency report",
        "",
        "Generated by `scripts/check_report_consistency.py` (CI runs it on every pull request). Source of truth:",
        "the notebooks' saved results. MATCH = the value appears as the reports format it; CONFLICT = the KPI's own",
        "label is followed by a different number; MISSING = not stated in that format; n/a = the format does not",
        "exist for",
        "business problem (BP8 has no Gate 7 rollup files). pack_* = the section-12 executive report pack",
        "(one feed per BP -> HTML, PDF, Word, Excel, PowerPoint, Power BI KPI table), checked the same way.",
        "",
        "## Per business problem",
        "",
        "| BP | KPI | Value (source) | " + " | ".join(FORMATS) + " |",
        "|---|---|---|" + "---|" * len(FORMATS),
    ]
    by = {}
    for k, fmt, c in rows:
        by.setdefault((k.bp, k.name), (k, {}))[1][fmt] = c
    for (_bp, _n), (k, cells) in by.items():
        val = (
            f"{int(k.value):,}"
            if k.kind == "count"
            else (f"{k.value:.1f}x" if k.kind == "multiple" else f"{k.value:.4f}")
        )
        star = " ★" if k.headline else ""
        lines.append(
            f"| {k.bp.upper()} | {k.name}{star} | {val} ({k.source}) | "
            + " | ".join(cells[f].status for f in FORMATS)
            + " |"
        )
    lines += [
        "",
        "★ headline KPI: MISSING fails the check in the dashboard, report and deck.",
        "",
        "## Suite roll-up vs each BP's own results",
        "",
        "The suite roll-up reports each BP's tier, champion and disparate-impact status (not the BP metrics); each",
        "statement is compared with the BP's own Gate 7 manifest (BP1/BP2 tiers via the suite's documented gate-6",
        "rule).",
        "",
    ]
    sf = list(suite_files())
    lines += ["| BP | KPI | " + " | ".join(sf) + " |", "|---|---|" + "---|" * len(sf)]
    bys = {}
    for k, fmt, c in suite:
        bys.setdefault((k.bp, k.name), {})[fmt] = c
    for (bp, n), cells in bys.items():
        lines.append(f"| {bp.upper()} | {n} | " + " | ".join(cells[f].status for f in sf) + " |")
    counts: dict[str, int] = {}
    for _k, _f, c in rows + suite:
        counts[c.status] = counts.get(c.status, 0) + 1
    lines += ["", "## Totals", "", " · ".join(f"{s}: {n}" for s, n in sorted(counts.items()))]
    conf = [(k, f, c) for k, f, c in rows + suite if c.status == "CONFLICT"]
    if conf:
        lines += ["", "## Conflicts", ""]
        for k, f, c in conf:
            for d in c.detail[:3]:
                lines.append(f"- {k.bp.upper()} {k.name} in {f}: `{d}`")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument(
        "--check", action="store_true", help="also fail if reports/consistency_report.md is out of date"
    )
    a = ap.parse_args()
    rows, suite = run()
    md = render(rows, suite)
    if a.check and (not OUT.exists() or OUT.read_text(encoding="utf-8") != md):
        print("reports/consistency_report.md is out of date - run python scripts/check_report_consistency.py")
        return 1
    if not a.check:
        OUT.write_text(md, encoding="utf-8")
    if a.stdout:
        print(md)
    bad = failures(rows, suite)
    for b in bad:
        print(b)
    print(f"{len(bad)} failure(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
