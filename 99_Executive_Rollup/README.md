# 99 Executive Roll-up

The executive roll-up of all eight business problems, in the Corporate Credit Risk IQ `99_Executive_Rollup` pattern.

| Path | What it is |
|---|---|
| `artifacts/BP1_rollup.json` ... `BP8_rollup.json` | One roll-up record per unit (title, tier, champion, KPIs, documented thresholds met, live link), written from that unit's feed |
| `artifacts/99_Executive_Rollup_summary.json` | Suite totals computed only from the eight records |
| `reports/` | The roll-up in every format: HTML, PDF, Word, Excel, PowerPoint, Power BI pack (placeholder `.pbix` + CSVs + guide), charts - see [reports/README.md](reports/README.md) |

Built by `python scripts/build_report_pack.py` (the roll-up "notebook" is that script: it needs no raw data, so it
runs anywhere). `tests/shared/test_report_pack.py` checks that the roll-up's per-unit figures equal each unit's own
feed, and `scripts/check_report_consistency.py` reads the roll-up files themselves.

The older Gate 7 suite roll-up (built by `notebooks/00_suite_executive_rollup`) stays in
`reports/00_suite_executive_rollup/`; both are checked for the same figures.
