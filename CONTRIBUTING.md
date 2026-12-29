# Contributing

This is an independent portfolio project, built and run by one person (see the
[Execution boundary](README.md#execution-boundary-standing-rule-disclosed-on-purpose) section of the
README) — it isn't currently seeking external code contributions.

If you spot a real bug, a factual error, or a broken link, please open a GitHub issue describing it. Pull
requests are welcome for typo fixes and documentation clarity, but any change to notebook logic, model
code, or reported numbers has to go through this project's own standing rule: the change is proposed,
the owner runs it for real on their own machine, and the result is what gets merged — never a claimed
result that wasn't actually executed.

## Local setup
```bash
make install          # editable src/ install + requirements.txt
make dev              # lint/type-check tools, operations layer, pre-commit hooks
make check            # everything CI runs on Python code: lint, mypy, bandit, tests, notebook syntax, site --check
```
`make help` lists every command (local stack, smoke and load tests, Kubernetes validation, alert-rule tests,
MLflow registration, the Prefect pipeline and the MCP server). A pull request must pass `make check`; the CI
workflow additionally builds and load-tests every service container and runs the security scans.

Numbers in the README and on the site are generated from the saved results by `scripts/build_site.py` - edit the
saved result (by re-running its notebook), never the number. Anything not computed by a notebook is labelled
ASSUMPTION.
