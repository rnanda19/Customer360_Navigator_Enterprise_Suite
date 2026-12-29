# 0008 - README results, site and diagram are generated from saved results
**Status:** accepted (2026-12-29)

**Decision.** `scripts/build_site.py` reads the notebooks' artifacts and writes the README results block, the GitHub
Pages site (served from the main branch root) and, through `docs/architecture/build_architecture.py`, the
architecture diagram. CI runs `--check` and a test compares the block with the saved results.

**Consequences.** A hand-written figure cannot drift (the stale "646 tests" is the example that prompted this).
Changing a number means re-running its notebook.
