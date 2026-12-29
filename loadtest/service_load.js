// k6 load test for one Customer360 Navigator service - run by CI against every container on every pull request.
//   docker run --rm -i --network host -e SERVICE=bp7 -e BASE_URL=http://127.0.0.1:8007 -e API_KEY=... \
//     grafana/k6 run - < loadtest/service_load.js
// Load: a constant RATE requests per second (default 200) for DURATION (default 60 s) against one container with one
// worker, on the service's main authenticated route. The test FAILS unless p95 latency < 50 ms (the alerting
// objective), < 1% errors and > 99% of checks pass. Inputs are synthetic or real public IDs - no customer data.
import http from 'k6/http';
import { check } from 'k6';

const SERVICE = __ENV.SERVICE || 'bp7';
const BASE = __ENV.BASE_URL || 'http://127.0.0.1:8007';
const KEY = __ENV.API_KEY || '';
const RATE = parseInt(__ENV.RATE || '200');
// real Complaint IDs from the committed BP7 Gate 5 artifact (CI passes several, comma separated)
const IDS = (__ENV.COMPLAINT_IDS || '8654084').split(',').map((s) => parseInt(s));
const HEADERS = { 'Content-Type': 'application/json', 'X-API-Key': KEY };
const TEXTS = ['my card was lost', 'where is my transfer', 'why was i charged a fee', 'please block my card'];
const BP2_COLS = ['Product', 'Sub-product', 'Issue', 'Sub-issue', 'State', 'Submitted via', 'common_taxonomy_bucket'];
const BP3_COLS = ['Product', 'Sub-product', 'Issue', 'Sub-issue', 'State', 'Submitted via'];

export const options = {
  scenarios: {
    load: {
      executor: 'constant-arrival-rate',
      rate: RATE,
      timeUnit: '1s',
      duration: __ENV.DURATION || '60s',
      preAllocatedVUs: 50,
      maxVUs: 200,
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<50'],
    http_req_failed: ['rate<0.01'],
    checks: ['rate>0.99'],
  },
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
};

function pick(a) {
  return a[Math.floor(Math.random() * a.length)];
}

function item(cols) {
  const o = { Company: pick(['Synthetic Bank A', 'Synthetic Bank B']) };
  for (const c of cols) o[c] = pick(['synthetic_a', 'synthetic_b']);
  return o;
}

const CALLS = {
  bp1: () => http.post(`${BASE}/predict`, JSON.stringify({ texts: [pick(TEXTS)] }), { headers: HEADERS }),
  bp2: () => http.post(`${BASE}/predict`, JSON.stringify({ items: [item(BP2_COLS)] }), { headers: HEADERS }),
  bp3: () => http.post(`${BASE}/predict`, JSON.stringify({ items: [item(BP3_COLS)] }), { headers: HEADERS }),
  bp4: () => http.get(`${BASE}/clusters?limit=20&offset=${Math.floor(Math.random() * 100)}`, { headers: HEADERS }),
  bp5: () => http.get(`${BASE}/report/outcome_1_intervention_required/top-drivers`, { headers: HEADERS }),
  bp6: () => http.get(`${BASE}/evidence`, { headers: HEADERS }),
  bp7: () => http.get(`${BASE}/decide/${pick(IDS)}`, { headers: HEADERS }),
  activation: () =>
    http.post(
      `${BASE}/activation/case`,
      JSON.stringify({ complaint_id: String(pick(IDS)), recommended_action: 'PRIORITY_QUEUE_REVIEW', reason_codes: ['LOAD'] }),
      { headers: HEADERS },
    ),
};

export default function () {
  const res = CALLS[SERVICE]();
  check(res, { 'status 200': (r) => r.status === 200 });
}

export function handleSummary(data) {
  const m = data.metrics;
  const v = (name, stat) => (m[name] && m[name].values[stat] !== undefined ? m[name].values[stat] : null);
  const out = {
    service: SERVICE,
    rate_rps: RATE,
    requests: v('http_reqs', 'count'),
    achieved_rps: v('http_reqs', 'rate'),
    error_rate: v('http_req_failed', 'rate'),
    p50_ms: v('http_req_duration', 'p(50)'),
    p95_ms: v('http_req_duration', 'p(95)'),
    p99_ms: v('http_req_duration', 'p(99)'),
  };
  return { stdout: JSON.stringify(out, null, 2) + '\n' };
}
