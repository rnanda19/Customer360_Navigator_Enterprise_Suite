# 0009 - One feed per business problem renders every report format
**Status:** accepted (2026-12-30)

**Context.** The Gate 7 rollups were written by eight separate helper modules, so each format (dashboard, Word,
workbook, deck) carried its own copy of the figures, and BP2/BP3/BP8 lacked some formats. Corporate Credit Risk IQ
solved the same problem with one feed per business problem (its ADR 0002).

**Decision.** `src/reporting/exec_report.py` is vendored from Corporate Credit Risk IQ. `src/reporting/c360_feeds.py`
builds one feed per unit from that unit's saved results only; `scripts/build_report_pack.py` renders it to Word,
Excel (tables + native charts), PowerPoint, PDF, offline interactive HTML (ECharts, filters, light/dark) and a Power
BI pack (empty placeholder `.pbix` + star-schema CSVs + guide). The executive roll-up (`99_Executive_Rollup/`) is
built only from the units' roll-up records. Every format prints a "Same truth" line with the feed's SHA-256.

**Consequences.** All six formats show the same numbers by construction; `--check` (CI) recomputes the feeds and
compares their hashes with `reports/report_pack_manifest.json`, and `scripts/check_report_consistency.py` reads the
rendered files themselves. Office/PDF files are not byte-reproducible, so CI compares feeds, not binaries. The
Gate 7 rollups stay as the historical, notebook-built record.
