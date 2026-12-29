# 0004 - BP7 serves precomputed decisions through a startup row-offset index
**Status:** accepted (2026-12-29)

**Context.** BP7 answers `GET /decide/{id}` from its Gate 5 CSV (1,048,575 rows, 542,882,377 bytes). The original
per-request lazy Polars scan took about 0.7 s per lookup on a laptop - far above the 50 ms objective - and an eager
load would not fit the 512 MB Render instance.

**Decision.** At startup, build two sorted int64 arrays (Complaint ID, byte offset) - about 16 MB - and read one line
per lookup, parsed by Polars with the same inferred schema. A file whose newline count does not match its row count,
or a parsed id that does not match, disables the index and falls back to the original scan (`C360_BP7_ROW_INDEX=0`
also turns it off).

**Consequences.** Sub-millisecond lookups in local measurement; equivalence with the scan was checked on 5,000 random
real ids (0 mismatches) and is unit-tested. Startup reads the file once more (about 1 s locally).
