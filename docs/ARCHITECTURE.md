# Architecture

```mermaid
flowchart LR
  UI[React / TypeScript workspace] --> API[FastAPI on loopback]
  API --> DB[(SQLite run history)]
  API --> Q[Single worker queue]
  Q --> C[Sandboxed Chromium]
  C --> A[Fresh accept context]
  C --> R[Fresh reject context]
  A --> F[Three local fixtures]
  R --> F
  Q --> E[Metadata + actual PNGs]
  E --> DB
  E --> X[HTML / CSV / JSON]
  X --> UI
```

`config.py` owns the strict target catalog/CSV parser. `store.py` persists queue
state and results. `service.py` owns one worker thread and a POSIX file lock for the
data directory. The Playwright sync API is created and used on that worker thread.
`engine.py` records observations and derives fixture-specific findings;
`reports.py` atomically writes exports. FastAPI serves the compiled frontend and
explicitly allowed report/screenshot filenames.

## Observation contract

Each target creates two fresh browser contexts; no accept-flow state is reused
for rejection. Each context navigates to the selected fixture and records a
500 ms baseline, captures a screenshot, clicks its configured choice, records
350 ms after the click, then captures another screenshot. Navigation waits are
bounded. Service workers and downloads are disabled. Browser routing allows only
the configured fixture/collector paths at the configured loopback origin.

Cookie classification recognizes the fixture's explicit names, not a universal
cookie taxonomy. A matched result requires positive acceptance evidence; lack of
an observed signal alone cannot produce a success. Unresponsive controls remain
inconclusive. Cookie presence and request counts are separate facts.

## Lifecycle

Runs transition from `queued` to `running`, then `completed`, `cancelled`,
`interrupted` or `failed`. A queued cancellation never enters the browser. Running
cancellation is checked between observation steps, retaining available evidence.
Restart recovery marks queued/running work interrupted, normalizes partial target
states, and prepares reports; it does not replay browser work. A second server
cannot own the same data directory. Up to three nonterminal runs are accepted.

## Local API

| Method/path | Purpose |
| --- | --- |
| `GET /api/health` | Version and controlled-demo status |
| `GET /api/catalog` | Exactly three canonical targets |
| `GET /api/demo.csv` | CSV with URLs for the current port |
| `POST /api/import` | Validate/deduplicate a `{ "csv": "…" }` import |
| `GET /api/runs` | Most recent 30 runs |
| `POST /api/runs` | Enqueue `{ "target_ids": ["gated", "early", "broken"] }` |
| `GET /api/runs/{id}` | Real progress, results and report readiness |
| `POST /api/runs/{id}/cancel` | Request cancellation |
| `GET /api/runs/{id}/files/{name}` | Allowlisted export/PNG download |
| `GET /api/openapi.json` | Machine-readable API contract |

## Evidence and boundaries

Persisted evidence contains cookie metadata **without values**, storage key names,
request URL/method/resource kind/phase and configured signal labels. URL userinfo,
query strings and fragments are stripped. Request headers/bodies are not stored.
PNG screenshots contain the visible synthetic fixture. Reports carry run status,
timestamps and the recorded browser environment. Partial observations are not
converted into zeros. Exports are served after report generation completes.

The app binds to loopback, checks host/origin, bounds write bodies including
chunked payloads, validates identifiers and resolves file paths within the run
directory. HTML escapes data and embeds screenshots under a script-free CSP.
CSV cells guard formula-leading content. These measures support a local demo;
there is no authentication, tenant isolation or public deployment configuration.
