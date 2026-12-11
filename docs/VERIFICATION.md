# Verification record

Recorded **2026-12-10** on macOS / Apple Silicon, Python **3.13.7**, Node.js
**26.7.0**, Playwright **1.64.1**, sandboxed Chromium **156.0.8078.4**. The fixture
browser viewport was **1280 × 900** with **500 ms before / 350 ms after** observation
windows. This is local verification; CI separately checks contracts/types/build.

## Contract checks

`python -m pytest -q`: **15 passed**, native integration deselected by default.
Checks cover CSV constraints/deduplication, queue limits, cancellation/persistence,
process ownership, URL/cookie value exclusions, classification requiring positive
acceptance evidence, escaped partial exports and formula-safe CSV, API origin/body/
file guards, and chunked body limits. A fresh venv installed successfully from the
complete SHA-256 locked requirements and passed the same checks.

## Native browser and recovery

`python -m pytest -q -m integration`: **1 passed**, 15 contract checks deselected.
The test starts a real server and sandboxed Chromium, checks all three observed
outcomes, accept/reject isolation, all **12 actual PNG downloads**, and all three
exports. It then stops/restarts the process: completed history survives, active
work becomes interrupted with partial evidence, queued work remains interrupted
without browser execution. [Machine-readable receipt](verification/native-runtime.json).

## Frontend

TypeScript check and Vite production build passed. `npm run test:e2e`:
**10 passed**, one worker, no retries. Scenarios cover a complete audit and actual
exports; valid/invalid CSV; queued/running cancellation; history reload/filtering;
real fixture links; failed submission without automatic replay; and layouts at
**320, 390, 768 and 1440 pixels** without document overflow. Unhandled page errors
and unexpected external browser requests fail the suite. The published UI images
are captures from this workflow.

Responsive checks use Chromium viewports, not physical phones. macOS execution is
verified; native Linux/Windows browser behavior is not claimed. The Starlette test
adapter currently emits a deprecation warning about its httpx integration; tests
pass without suppressing it. This warning is not an application runtime failure.

## Dependencies

Hash-verified Python install and clean npm lock install completed. Dated Python/npm
advisory results and license inventories are linked from [THIRD_PARTY.md](THIRD_PARTY.md).

## Evidence limits

The fixtures are deterministic synthetic pages. These checks establish this local
workflow, not coverage of third-party sites, general CMP detection, legal rules,
long-delayed requests, every browser or production service operation. HTML/CSV/JSON
in `sample-report/` are actual exports from the browser suite, with original local
URLs, timestamps, statuses and screenshots retained.

## Current 1.2 release

**Consent Observatory 1.2.0** uses a distinct working interface: Experiment workspace: independent choice sessions, complete browser captures and bounded findings. Current captures come from the actual local application. [Paired design QA](../design-qa.md) and [implementation CI](https://github.com/SemmAlexx/consent-observatory/actions/runs/48829869134) record the observations; the original verification below remains historical evidence. The retained 1.0 video shows the earlier name/interface.

15 domain/contract checks and 10 browser scenarios passed on the implementation commit, plus 1 separate native integration check. Only the three local fixture URLs are supported. This observes configured behavior; it does not scan arbitrary websites or issue a legal/GDPR compliance verdict. One local operator, short observation windows and no authentication.
