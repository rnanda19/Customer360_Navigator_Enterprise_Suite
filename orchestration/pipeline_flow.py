"""Orchestrate the Customer360 Navigator pipeline with Prefect: every gate notebook, in dependency order.

Order: 00 hardware benchmark -> 01 data acquisition and profiling -> BP1 ... BP8 (gate 1 -> gate 7 within each,
fairness investigations after gate 4, model persistence after gate 6, executive rollup last) -> 00 suite rollup.
BP6 needs BP1-BP5's Gate 7 manifests and BP7 needs BP2-BP4, which this order guarantees. Preserved *BACKUP*
notebooks are never run. Notebooks run one at a time on purpose - each already applies its own WARP resource caps.
Executed copies go to orchestration/runs/<timestamp>/; the notebooks in the repository are never modified.

    pip install -r requirements-ops.txt
    python orchestration/pipeline_flow.py --plan                # show the order, run nothing
    python orchestration/pipeline_flow.py --only bp7            # one business problem
    python orchestration/pipeline_flow.py --from bp6            # resume from a business problem
    python orchestration/pipeline_flow.py --serve-monitoring    # gate-6 monitoring notebooks on the 1st of each month
    prefect server start  (optional)                            # dashboard of runs at http://127.0.0.1:4200
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("PREFECT_SERVER_ANALYTICS_ENABLED", "false")  # no usage data leaves the institution
NB_DIR = ROOT / "notebooks"
BPS = [f"bp{i}" for i in range(1, 9)]
MONITORING_CRON = "0 7 1 * *"  # 07:00 on the 1st of every month (machine's local time)


def _rank(nb: Path) -> tuple[float, str]:
    """Position inside one business problem: gates by number, then the extra notebooks where they belong."""
    name = nb.stem
    m = re.search(r"_g(\d)_", name + "_")
    if m:
        return (float(m.group(1)), name)
    if "disparate_impact" in name or "fairness" in name:
        return (4.5, name)
    if "persistence" in name:
        return (6.5, name)
    if "executive_rollup" in name:
        return (7.0, name)
    return (8.0, name)


def plan() -> list[tuple[str, Path, str]]:
    """(group, notebook, kind) in dependency order."""
    steps: list[tuple[str, Path, str]] = []
    for pre in ("00_hardware_benchmark", "01_data_acquisition_profiling"):
        steps += [("platform", p, "platform") for p in sorted((NB_DIR / pre).glob("*.ipynb"))]
    for bp in BPS:
        folders = sorted(NB_DIR.glob(f"{bp}_*"))
        nbs = [p for f in folders for p in f.glob("*.ipynb") if "BACKUP" not in p.name]
        for nb in sorted(nbs, key=_rank):
            kind = "monitoring" if "_g6_" in nb.name else "gate"
            steps.append((bp, nb, kind))
    steps += [("suite", p, "report") for p in sorted((NB_DIR / "00_suite_executive_rollup").glob("*.ipynb"))]
    return steps


def select(steps, start: str | None, only: str | None):
    if only:
        steps = [s for s in steps if only in (s[0], s[2])]
    if start:
        groups = [s[0] for s in steps]
        if start not in groups:
            raise SystemExit(f"--from {start}: not a group ({', '.join(dict.fromkeys(groups))})")
        steps = steps[groups.index(start) :]
    if not steps:
        raise SystemExit("nothing to run")
    return steps


def run_notebook(nb_path: str, out_dir: str, kernel: str, timeout_s: int) -> dict[str, Any]:
    """Execute one notebook with its own folder as the working directory; save the executed copy."""
    import nbformat
    from nbclient import NotebookClient

    p = Path(nb_path)
    os.environ.setdefault("C360_PROJECT_ROOT", str(ROOT))  # the notebooks' own resolver honours this first
    nb = nbformat.read(p, as_version=4)
    t0 = time.perf_counter()
    client = NotebookClient(
        nb, timeout=timeout_s, kernel_name=kernel, resources={"metadata": {"path": str(p.parent)}}
    )
    try:
        client.execute()
    finally:
        out = Path(out_dir) / p.parent.name / p.name
        out.parent.mkdir(parents=True, exist_ok=True)
        nbformat.write(nb, out)
    return {"notebook": p.name, "seconds": round(time.perf_counter() - t0, 1), "executed_copy": str(out)}


def as_params(steps) -> list[list[str]]:
    return [[g, str(nb), k] for g, nb, k in steps]


def build_flow():
    from prefect import flow, get_run_logger, task

    nb_task = task(run_notebook, name="run-notebook", retries=0, log_prints=True)

    @flow(name="customer360-pipeline", log_prints=True)
    def pipeline(steps: list, kernel: str = "python3", timeout_s: int = 7200) -> list:
        log = get_run_logger()
        run_dir = ROOT / "orchestration" / "runs" / datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        results = []
        for group, nb, kind in steps:
            log.info(f"{group} ({kind}) -> {Path(nb).name}")
            results.append(
                nb_task.with_options(name=Path(nb).stem[:60])(str(nb), str(run_dir), kernel, timeout_s)
            )
        log.info(f"{len(results)} notebooks run; executed copies in {run_dir}")
        return results

    return pipeline


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plan", action="store_true", help="print the run order and exit")
    ap.add_argument("--from", dest="start", help="group to resume from, e.g. bp6")
    ap.add_argument("--only", help="one group (platform, bp1..bp8, suite) or kind (gate, monitoring, report)")
    ap.add_argument("--kernel", default=os.environ.get("C360_KERNEL", "python3"))
    ap.add_argument("--timeout", type=int, default=7200, help="seconds per notebook")
    ap.add_argument(
        "--serve-monitoring", action="store_true", help="schedule the gate-6 monitoring notebooks"
    )
    ap.add_argument(
        "--cron", default=MONITORING_CRON, help=f"schedule for --serve-monitoring ({MONITORING_CRON})"
    )
    args = ap.parse_args()
    steps = select(plan(), args.start, args.only)
    if args.plan:
        for i, (group, nb, kind) in enumerate(steps, 1):
            print(f"{i:2d}. {group:<9} {kind:<10} {nb.relative_to(ROOT).as_posix()}")
        return
    if args.serve_monitoring:
        build_flow().serve(
            name="customer360-monthly-monitoring",
            cron=args.cron,
            parameters={"steps": as_params(select(plan(), None, "monitoring")), "kernel": args.kernel},
            tags=["customer360", "monitoring"],
        )
        return
    build_flow()(as_params(steps), kernel=args.kernel, timeout_s=args.timeout)


if __name__ == "__main__":
    main()
