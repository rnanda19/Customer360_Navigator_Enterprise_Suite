"""Smoke test one running Customer360 Navigator service (CI container job, staging and production deploys).

    python scripts/smoke_test.py --service bp7 --url http://127.0.0.1:8007 --key <api key>

Checks, for every service: /health 200, /ready 200 (the real or fixture artifact is loaded and verified),
security headers and X-Request-ID, open Prometheus metrics, 401 without a key and with a wrong key, then one real
authenticated call per service with the response shape checked, and one invalid request answered 4xx.
Standard library only, so it runs from a bare runner.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional

HEADERS = (
    "X-Content-Type-Options",
    "X-Frame-Options",
    "Referrer-Policy",
    "Content-Security-Policy",
    "Cross-Origin-Resource-Policy",
    "X-Request-ID",
)
METRICS_PATH = {"bp7": "/metrics/platform"}
BP2_COLUMNS = [
    "Product",
    "Sub-product",
    "Issue",
    "Sub-issue",
    "State",
    "Submitted via",
    "common_taxonomy_bucket",
    "Company",
]
BP3_COLUMNS = ["Product", "Sub-product", "Issue", "Sub-issue", "State", "Submitted via", "Company"]


class Client:
    def __init__(self, url: str, key: str) -> None:
        self.url, self.key = url.rstrip("/"), key

    def call(
        self, method: str, path: str, body: Optional[dict] = None, key: Optional[str] = None, headers=None
    ):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.url + path, data=data, method=method)
        req.add_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        if key is not None:
            req.add_header("X-API-Key", key)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:  # nosec B310 - operator-supplied URL
                raw = resp.read()
                return resp.status, {k.lower(): v for k, v in resp.headers.items()}, raw
        except urllib.error.HTTPError as err:
            return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read()

    def json(self, method: str, path: str, body: Optional[dict] = None, expect: int = 200, **kw) -> Any:
        status, _, raw = self.call(method, path, body, key=self.key, **kw)
        check(status == expect, f"{method} {path} -> {status} (expected {expect}): {raw[:300]!r}")
        return json.loads(raw) if raw else None


FAILURES: list[str] = []


def check(ok: bool, what: str) -> None:
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        FAILURES.append(what)


def common(c: Client, service: str, protected: tuple[str, str, Optional[dict]]) -> None:
    status, headers, _ = c.call("GET", "/health", headers={"X-Request-ID": "smoke-test-1"})
    check(status == 200, f"/health 200 (got {status})")
    check(headers.get("x-request-id") == "smoke-test-1", "X-Request-ID echoed")
    for h in HEADERS:
        check(h.lower() in headers, f"security header {h}")
    status, _, raw = c.call("GET", "/ready")
    check(status == 200, f"/ready 200 - artifact loaded and verified (got {status}: {raw[:200]!r})")
    status, _, raw = c.call("GET", METRICS_PATH.get(service, "/metrics"))
    check(status == 200 and b"c360_requests_total" in raw, "Prometheus metrics open and populated")
    method, path, body = protected
    status, _, _ = c.call(method, path, body)
    check(status == 401, f"{method} {path} without a key -> 401 (got {status})")
    status, _, _ = c.call(method, path, body, key="definitely-not-the-key")
    check(status == 401, f"{method} {path} with a wrong key -> 401 (got {status})")


def bp1(c: Client) -> None:
    common(c, "bp1", ("POST", "/predict", {"texts": ["my card was lost"]}))
    out = c.json("POST", "/predict", {"texts": ["my card was lost", "where is my transfer"]})
    check(
        len(out["predictions"]) == 2 and 0 <= out["predictions"][0]["confidence"] <= 1, "BP1 two predictions"
    )
    c.json("POST", "/predict", {"texts": [" "]}, expect=422)


def _structured(c: Client, service: str, columns: list[str]) -> dict:
    item = {col: "synthetic_a" for col in columns}
    item["Company"] = "Synthetic Bank A"
    common(c, service, ("POST", "/predict", {"items": [item]}))
    out = c.json("POST", "/predict", {"items": [item]})
    c.json("POST", "/predict", {"items": []}, expect=422)
    return out


def bp2(c: Client) -> None:
    out = _structured(c, "bp2", BP2_COLUMNS)
    check(bool(out["predictions"][0]["predicted_label"]), "BP2 friction label returned")


def bp3(c: Client) -> None:
    out = _structured(c, "bp3", BP3_COLUMNS)
    p = out["predictions"][0]
    check(
        p["predicted_label"] in (0, 1) and 0 <= p["probability_positive_class"] <= 1,
        "BP3 escalation probability",
    )


def bp4(c: Client) -> None:
    common(c, "bp4", ("GET", "/clusters?limit=1", None))
    page = c.json("GET", "/clusters?limit=1")
    check(page["total_matching"] >= 1 and len(page["items"]) == 1, "BP4 cluster page")
    first = page["items"][0]
    q = urllib.parse.urlencode(
        {
            "company": first["company"],
            "product": first["product"],
            "sub_product": first["sub_product"],
            "issue": first["issue"],
            "sub_issue": first["sub_issue"],
        }
    )
    rec = c.json("GET", f"/cluster/lookup?{q}")
    check(
        rec["review_priority_tier"] == first["review_priority_tier"], "BP4 exact-key lookup matches the page"
    )
    c.json("GET", "/clusters/tiers/NOT_A_TIER", expect=422)


def bp5(c: Client) -> None:
    common(c, "bp5", ("GET", "/outcomes", None))
    outcomes = c.json("GET", "/outcomes")
    loaded = [o for o, ok in outcomes["outcomes_loaded"].items() if ok]
    check(bool(loaded), "BP5 at least one real Gate 5 report loaded")
    top = c.json("GET", f"/report/{loaded[0]}/top-drivers")
    check(isinstance(top, dict) and bool(top), "BP5 top drivers")
    c.json("GET", "/report/not_an_outcome/top-drivers", expect=422)


def bp6(c: Client) -> None:
    common(c, "bp6", ("GET", "/evidence", None))
    ev = c.json("GET", "/evidence")
    check(ev["n_evidence_citations"] > 0, f"BP6 real evidence citations ({ev['n_evidence_citations']})")


def bp7(c: Client) -> None:
    cid = int(os.environ.get("C360_SMOKE_COMPLAINT_ID", "8654084"))
    common(c, "bp7", ("GET", f"/decide/{cid}", None))
    info = c.json("GET", "/model-info")
    check(
        info.get("status") == "ok" and info.get("live_row_count", 0) > 0,
        f"BP7 model-info ({info.get('live_row_count')})",
    )
    rec = c.json("GET", f"/decide/{cid}")
    check(
        rec["complaint_id"] == cid and bool(rec["recommended_action"]),
        f"BP7 real decision {rec['recommended_action']}",
    )
    c.json("GET", "/decide/1", expect=404)
    c.json("GET", "/decide/not-a-number", expect=422)


def activation(c: Client) -> None:
    body = {
        "complaint_id": "8654084",
        "recommended_action": "PRIORITY_QUEUE_REVIEW",
        "reason_codes": ["SMOKE"],
    }
    common(c, "activation", ("POST", "/activation/case", body))
    out = c.json("POST", "/activation/case", body)
    check(out["system"] == "SIMULATED_CASE_MANAGEMENT", "Activation simulated case created")
    c.json("POST", "/activation/case", {"complaint_id": "1"}, expect=422)


RUNNERS = {
    "bp1": bp1,
    "bp2": bp2,
    "bp3": bp3,
    "bp4": bp4,
    "bp5": bp5,
    "bp6": bp6,
    "bp7": bp7,
    "activation": activation,
}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--service", required=True, choices=sorted(RUNNERS))
    p.add_argument("--url", required=True)
    p.add_argument("--key", required=True)
    a = p.parse_args()
    RUNNERS[a.service](Client(a.url, a.key))
    print(f"\n{a.service}: {len(FAILURES)} failure(s)")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
