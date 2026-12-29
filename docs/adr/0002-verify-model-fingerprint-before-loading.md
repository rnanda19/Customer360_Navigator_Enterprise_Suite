# 0002 - Verify the SHA-256 fingerprint before unpickling a model bundle
**Status:** accepted (2026-12-29)

**Context.** joblib/pickle files can execute code when opened. The BP1-BP3 bundles are produced on the owner's
machine and copied into images.

**Decision.** `load_model_bundle()` reads the bytes, compares their SHA-256 (constant time) with the metadata's
`joblib_sha256`, `C360_MODEL_SHA256` or the `<bundle>.sha256` sidecar, and only then unpickles. A mismatch or a
missing fingerprint is refused (`C360_ALLOW_UNVERIFIED_MODEL=1` exists for local development only).

**Consequences.** A swapped or truncated file never runs; the service starts, `/ready` answers 503 with a public
reason, and `C360ModelIntegrityFailure` fires. Readiness verdicts already re-hashed bundles; serving now does too.
