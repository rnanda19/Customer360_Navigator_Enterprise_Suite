"""Section 12: the executive report pack (one feed -> every format), the roll-up, the documented-threshold scorecard
and the governance pack stay tied to the saved results."""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from reporting import exec_report as XR  # noqa: E402
from reporting.c360_criteria import PERF_THRESHOLDS, UNITS, scorecard, totals  # noqa: E402
from reporting.c360_feeds import rollup_feed, unit_feed  # noqa: E402

FORMATS = ("word", "excel", "pptx", "pdf", "html")


def _text(path: Path) -> str:
    import check_report_consistency as crc

    return re.sub(r"\s+", "", crc.extract_text(path))


def _out(base: Path, code: str) -> dict:
    o = {
        k: base / f"{code}.{e}"
        for k, e in (("word", "docx"), ("excel", "xlsx"), ("pptx", "pptx"), ("pdf", "pdf"))
    }
    o.update({"html": base / f"{code}.html", "powerbi_dir": base / "pbi", "pbix_name": f"{code}.pbix"})
    return o


@pytest.fixture(scope="module")
def feeds(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("charts")
    return {bp: unit_feed(ROOT, bp, tmp / bp) for bp in UNITS}


def test_every_format_is_written_and_carries_the_same_truth_hash(feeds, tmp_path):
    feed = feeds["bp6"]
    paths = XR.build_all(feed, _out(tmp_path, "BP6"))
    digest = XR.feed_hash(feed)
    for fmt in FORMATS:
        assert paths[fmt].stat().st_size > 1000, fmt
        assert digest in _text(paths[fmt]), f"{fmt} lacks the feed hash"
    assert paths["powerbi_pbix"].stat().st_size == 0  # placeholder, said so in the guide
    guide = paths["powerbi_guide"].read_text(encoding="utf-8")
    assert "PLACEHOLDER" in guide and digest in guide
    kpis = (tmp_path / "pbi" / "data" / "BP6_kpis.csv").read_text(encoding="utf-8")
    assert all(str(k["value"]) in kpis for k in feed["kpis"])


def test_feed_hash_changes_with_any_figure(feeds):
    feed = dict(feeds["bp1"])
    before = XR.feed_hash(feed)
    feed["kpis"] = [dict(k) for k in feed["kpis"]]
    feed["kpis"][0]["value"] = "0.0000"
    assert XR.feed_hash(feed) != before


def test_rollup_equals_each_unit(feeds, tmp_path):
    roll = rollup_feed(ROOT, feeds, tmp_path)
    units = {u["business_problem"]: u for u in roll["_summary"]["units"]}
    for bp, f in feeds.items():
        assert units[bp.upper()] == f["_rollup"]
        saved = json.loads(
            (ROOT / f"99_Executive_Rollup/artifacts/{bp.upper()}_rollup.json").read_text("utf-8")
        )
        assert saved == f["_rollup"], f"{bp}: committed roll-up record is stale"
    met, total = totals(scorecard(ROOT))
    assert (
        roll["_summary"]["documented_thresholds_met"],
        roll["_summary"]["documented_thresholds_total"],
    ) == (
        met,
        total,
    )
    assert roll["_summary"]["recommended_for_production"] == sum(
        1 for f in feeds.values() if f["_rollup"]["tier"] == "RECOMMENDED FOR PRODUCTION"
    )


def test_committed_pack_was_rendered_from_todays_feeds(feeds):
    manifest = json.loads((ROOT / "reports/report_pack_manifest.json").read_text(encoding="utf-8"))
    for bp, f in feeds.items():
        digest = XR.feed_hash(f)
        assert manifest["units"][bp.upper()]["feed_sha256"] == digest, bp
        base = ROOT / "reports" / UNITS[bp][0]
        for sub, ext in (("word", "docx"), ("html", "html"), ("powerpoint", "pptx")):
            assert digest in _text(base / sub / f"{bp.upper()}_Executive_Report.{ext}"), (bp, sub)


def test_report_pack_and_governance_are_current():
    for script in ("build_report_pack.py", "build_governance.py"):
        out = subprocess.run(
            [sys.executable, f"scripts/{script}", "--check"], cwd=ROOT, capture_output=True, text=True
        )
        assert out.returncode == 0, script + out.stdout + out.stderr


def test_performance_thresholds_match_the_registry_gate():
    tree = ast.parse((ROOT / "src/mlops/governance.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.AnnAssign)
            and getattr(node.target, "id", "") == "MODEL_PERFORMANCE_THRESHOLDS"
        ):
            assert node.value is not None
            assert ast.literal_eval(node.value) == PERF_THRESHOLDS
            return
    pytest.fail("MODEL_PERFORMANCE_THRESHOLDS not found")


def test_scorecard_is_read_from_saved_results_and_discloses_the_fairness_failure():
    rows = scorecard(ROOT)
    assert {r["unit"] for r in rows} == {bp.upper() for bp in UNITS}
    assert all(r["documented_in"] and r["source"] for r in rows)
    fails = [r["id"] for r in rows if r["result"] == "FAIL"]
    assert fails == ["BP3-FAIR-45"]  # the disclosed BP3 adverse-impact finding, nothing else
