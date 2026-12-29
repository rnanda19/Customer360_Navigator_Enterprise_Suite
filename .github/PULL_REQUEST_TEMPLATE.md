## Summary

## Which business problem(s) / service(s) does this touch?

## Verification
- [ ] `make check` passes locally (lint, mypy, tests, notebook syntax, site `--check`)
- [ ] If a saved result changed: `python scripts/build_site.py` re-run and the README/site diff reviewed
- [ ] If this touches a gate notebook: re-run it for real and update the corresponding `configs/*.yaml`
      gate block + `docs/evidence_ledger/EVIDENCE_LEDGER.md` entry (never hand-edit the gate block)
- [ ] If this touches a service: its smoke test passes (`python scripts/smoke_test.py --service <svc> ...`)
- [ ] No new number in docs that is not read from a saved result (anything else is labelled ASSUMPTION)

## Anything intentionally left out of scope for this PR?
