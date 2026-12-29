"""
tests/test_platform_ops.py - Customer360 Navigator (v1.2.0 platform pass)

The operations layer stays consistent with the code and the saved results: the site and README are current, the
compose/Kubernetes/alerting config covers all 8 services, alert rules only use metrics the services export, the
Prefect plan covers every gate notebook, the MLflow alias follows the governance tier, and the CI fixtures are
loadable, verified and labelled synthetic.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
USER = "rn" + "and"  # assembled so this file does not match its own scan
SERVICES = [
    "bp1-inference-service",
    "bp2-inference-service",
    "bp3-inference-service",
    "bp4-decision-service",
    "bp5-driver-service",
    "bp6-resolution-service",
    "bp7-decision-engine-service",
    "activation-service",
]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_site_and_readme_are_current():
    out = subprocess.run(
        [sys.executable, "scripts/build_site.py", "--check"], cwd=ROOT, capture_output=True, text=True
    )
    assert out.returncode == 0, out.stdout + out.stderr


def test_readme_results_block_matches_saved_results():
    site = _load("build_site", "scripts/build_site.py")
    r = site.results()
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    block = readme[readme.index(site.START) : readme.index(site.END)]
    report = json.loads(
        (
            ROOT
            / "notebooks/bp1_customer_intent_classification/artifacts/gate3_champion_test_classification_report.json"
        ).read_text(encoding="utf-8")
    )
    assert f"{report['accuracy']:.4f}" in block
    assert f"{r['air7']:.3f}" in block and "CONDITIONAL - GOVERNANCE REVIEW REQUIRED" in block
    assert "646" not in readme, "the stale hand-written test count must not come back"


def test_every_site_link_resolves_case_sensitively():
    site = _load("build_site", "scripts/build_site.py")
    for _g, _t, _f, rel in site.report_files():
        assert (ROOT / rel).is_file(), rel
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    for href in re.findall(r'href="([^"#:]+)"', index):
        assert (ROOT / href.split("?")[0]).exists() or href.endswith("/"), href


def test_compose_runs_all_services_hardened_with_monitoring():
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    services = compose["services"]
    for name in SERVICES:
        svc = services[name]
        assert "C360_API_KEY" in svc["environment"]
    anchor = compose["x-service"]
    assert anchor["read_only"] is True and "no-new-privileges:true" in anchor["security_opt"]
    for image_service in ("prometheus", "alertmanager", "grafana"):
        assert "@sha256:" in services[image_service]["image"]


def test_kubernetes_base_has_every_control_on_every_service():
    base = ROOT / "deploy/k8s/base"
    for name in SERVICES:
        docs = list(yaml.safe_load_all((base / f"{name}.yaml").read_text(encoding="utf-8")))
        kinds = {d["kind"] for d in docs}
        assert {"Deployment", "Service", "HorizontalPodAutoscaler", "PodDisruptionBudget"} <= kinds
        assert all(d["metadata"].get("namespace") == "customer360" for d in docs)
        dep = next(d for d in docs if d["kind"] == "Deployment")
        spec = dep["spec"]["template"]["spec"]
        assert (
            spec["securityContext"]["runAsUser"] == 10001 and spec["securityContext"]["runAsGroup"] == 10001
        )
        c = spec["containers"][0]
        assert c["readinessProbe"]["httpGet"]["path"] == "/ready"
        assert c["securityContext"]["readOnlyRootFilesystem"] is True
    ns = yaml.safe_load((base / "namespace.yaml").read_text(encoding="utf-8"))
    assert ns["metadata"]["labels"]["pod-security.kubernetes.io/enforce"] == "restricted"


def test_dockerfiles_pin_the_base_image_and_run_as_10001():
    for dockerfile in sorted((ROOT / "src/services/docker").glob("*/Dockerfile")):
        text = dockerfile.read_text(encoding="utf-8")
        assert "FROM python:3.11-slim@sha256:" in text, dockerfile
        assert "USER 10001:10001" in text and "HEALTHCHECK" in text and "--workers" in text, dockerfile


def test_alert_rules_only_use_metrics_the_services_export():
    rules = (ROOT / "deploy/observability/alerts.yml").read_text(encoding="utf-8")
    exported = set(
        re.findall(r'"(c360_[a-z_]+)"', (ROOT / "src/services/platform_security.py").read_text("utf-8"))
    )
    used = {m.removesuffix("_bucket") for m in re.findall(r"\b(c360_[a-z_]+)", rules)}
    assert used, "no platform metrics used"
    assert used <= exported, used - exported
    assert "0.768415" in rules  # BP7 drift alert grounded in the validated Gate 5 intervention rate


def test_bp7_drift_threshold_matches_the_saved_result():
    summary = json.loads(
        (
            ROOT
            / "notebooks/bp7_customer_navigator_decision_engine/artifacts/gate5_decision_layer_summary.json"
        ).read_text(encoding="utf-8")
    )
    assert summary["champion_stats"]["intervention_flag_rate"] == pytest.approx(0.768415)


def test_prefect_plan_covers_every_gate_notebook_in_dependency_order():
    flow = _load("pipeline_flow", "orchestration/pipeline_flow.py")
    steps = flow.plan()
    planned = {s[1] for s in steps}
    expected = {p for p in (ROOT / "notebooks").rglob("*.ipynb") if "BACKUP" not in p.name}
    assert planned == expected
    order = [s[0] for s in steps]
    assert order.index("bp5") < order.index("bp6") < order.index("bp7") < order.index("suite")
    assert any(s[2] == "monitoring" for s in steps)


def test_mlflow_alias_follows_the_governance_tier():
    reg = _load("register_model", "mlops/register_model.py")
    assert reg.alias_for("RECOMMENDED FOR PRODUCTION") == "champion"
    assert reg.alias_for("CONDITIONAL - GOVERNANCE REVIEW REQUIRED") == "conditional"
    assert reg.alias_for("Recommended for Decision-Support Use, With Monitoring") == "decision-support"
    plan = {s["bp"]: s for s in reg.summarise()}
    assert plan["bp3"]["alias"] == "conditional"


def test_ci_fixtures_are_verified_loadable_and_labelled_synthetic(tmp_path, monkeypatch):
    fixtures = _load("make_ci_fixtures", "scripts/make_ci_fixtures.py")
    from models.model_persistence import load_model_bundle

    for bp in ("bp1", "bp2", "bp3"):
        target = tmp_path / bp / fixtures.TARGETS[bp].name
        target.parent.mkdir(parents=True)
        builder = fixtures.build_bp1 if bp == "bp1" else (lambda p, b=bp: fixtures.build_structured(b, p))
        builder(target)
        fixtures._write_meta(bp, target, {})
        bundle = load_model_bundle(target)  # verifies the SHA-256 sidecar first
        assert bundle["champion_name"].startswith(fixtures.LABEL)
        meta = json.loads((target.parent / fixtures.METADATA[bp]).read_text(encoding="utf-8"))
        assert meta["synthetic_fixture"] is True
    assert (
        fixtures._is_real(tmp_path / "bp1" / fixtures.TARGETS["bp1"].name, fixtures.METADATA["bp1"]) is False
    )


def test_no_local_machine_paths_in_tracked_text_files():
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    bad = []
    for rel in tracked:
        p = ROOT / rel
        if p.suffix.lower() not in {
            ".py",
            ".md",
            ".json",
            ".yml",
            ".yaml",
            ".ipynb",
            ".txt",
            ".toml",
            ".log",
            ".pq",
            ".html",
            ".cff",
        }:
            continue
        if not p.is_file() or p.stat().st_size > 30_000_000:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        if rel == "tests/test_platform_ops.py":
            continue
        if re.search(
            r"C:(\\\\|\\|/)+Users(\\\\|\\|/)+" + USER + "|/Users/" + USER + "|" + USER + "a19@gmail", text
        ):
            bad.append(rel)
    assert not bad, bad


def test_activation_image_copies_every_module_it_imports():
    """Regression for the 2 Nov 2026 break: the slim Activation image must ship every services.* module it imports."""
    dockerfile = (ROOT / "src/services/docker/bp_activation_service/Dockerfile").read_text(encoding="utf-8")
    seen, todo = set(), ["bp_activation_service"]
    while todo:
        mod = todo.pop()
        if mod in seen:
            continue
        seen.add(mod)
        text = (ROOT / "src/services" / f"{mod}.py").read_text(encoding="utf-8")
        todo += re.findall(r"^from services\.([a-z_]+) import", text, flags=re.M)
        todo += re.findall(r"^from services import ([a-z_]+)", text, flags=re.M)
    for mod in seen:
        assert f"src/services/{mod}.py" in dockerfile, mod


def test_every_format_agrees_with_the_saved_results():
    """Section 11: no report, roll-up, model card, README or site page contradicts a saved result."""
    out = subprocess.run(
        [sys.executable, "scripts/check_report_consistency.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert out.returncode == 0, out.stdout + out.stderr


def test_suite_manifest_records_only_project_relative_paths():
    manifest = (
        ROOT / "notebooks/00_suite_executive_rollup/artifacts/suite_executive_rollup_manifest.json"
    ).read_text(encoding="utf-8")
    assert "/home/" not in manifest and ":\\\\" not in manifest
    sys.path.insert(0, str(ROOT / "src"))
    from reporting.suite_rollup_helpers import portable_paths

    root = Path("/x/repo")
    assert portable_paths({"/x/repo/a/b.json": {"path": "/x/repo/a/b.json"}}, root) == {
        "a/b.json": {"path": "a/b.json"}
    }
