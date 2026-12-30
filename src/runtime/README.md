# src/runtime

Notebook runtime utilities - the owner's own files, copied unchanged from Corporate Credit Risk IQ
(`src/runtime/`, itself from BankHealth_IQ_K1/src/k1/runtime). They are kept byte-identical, so the linters and
bandit skip this folder (`pyproject.toml`, `.flake8`); they run on the laptop, not in the services or CI.

| File | What it does |
|---|---|
| `nb_runtime.py` | WARP limits: thread cap at 92% of logical CPUs (set before numpy/polars import), RAM guard at 92%, process priority one step up, and a 20 s cooling hold after each 10 minutes of running only if the hottest readable sensor is >= 50 C |
| `temp_monitor.py` | Small always-on-top temperature window (orange >= 50 C, red blinking >= 60 C) |
| `temp_sources.py` | Reads CPU/GPU/RAM/laptop temperatures from whatever sensor source the machine exposes; says so when none is readable |

Relation to the existing code: `src/utils/performance_setup.py` and `configs/resource_limits.yaml` already apply
the same WARP ceilings inside this project's gate notebooks. The committed notebooks were **not** re-executed and
were not edited to import this module (that would change their saved outputs). For a new run, add this optional
cell at the top of a notebook - it changes no result:

```python
try:
    import sys; sys.path.insert(0, str(PROJECT_ROOT / "src" / "runtime"))
    import nb_runtime
    rt = nb_runtime.start(monitor=True)   # thread cap 92%, RAM cap 92%, launches the temperature monitor
except Exception as exc:                  # optional: a missing sensor library never stops the notebook
    print("runtime helpers not started:", exc)
...
rt.tick("after stage X")                  # 20 s hold only after 10 min AND a sensor >= 50 C
rt.check_ram()                            # waits if RAM >= 92%
print(rt.summary())
```
