# Consent Observatory

**Current release: [Consent Observatory 1.2.0](https://github.com/SemmAlexx/consent-observatory/releases/tag/v1.2.0).** Experiment workspace: independent choice sessions, complete browser captures and bounded findings. [Current product captures](https://semmalexx.github.io/consent-observatory/) · [Design checks](design-qa.md) · [Name and compatibility](docs/NAME_CHANGE.md).

The full application runs locally. Public pages contain actual captures and a clearly labelled historical 1.0 recording. Only the three local fixture URLs are supported. This observes configured behavior; it does not scan arbitrary websites or issue a legal/GDPR compliance verdict. One local operator, short observation windows and no authentication.


**Local product release 1.2** · [Watch the real product](https://semmalexx.github.io/consent-observatory/) · [Download release](https://github.com/SemmAlexx/consent-observatory/releases/tag/v1.2.0) · [User guide](docs/USER_GUIDE.md) · [Released scope](docs/RELEASE_SCOPE.md)

The public walkthrough contains actual screens and a real local recording. Install the full application on your own machine with the prerequisite check, installer and launcher in the user guide.

**Consent behavior, with evidence.** A working local application that observes a
browser before and after accept/reject choices, keeps a persistent run history,
and exports the evidence for review.

Built with **React, TypeScript, FastAPI, SQLite and Playwright**. Original portfolio
project by [SemmAlexx](https://github.com/SemmAlexx), released under MIT.

![Actual Consent Observatory workspace after a completed three-fixture Chromium run](docs/images/workspace.png)

## What works

- Run three bundled consent scenarios, or select a subset. Import the same local
  targets through a validated CSV with duplicate removal.
- Observe accept and reject in **separate fresh Chromium contexts**. Capture actual
  screenshots, cookie metadata, storage key names and network request metadata.
- Inspect before-choice, after-accept and after-reject evidence in the responsive UI.
- Queue runs, follow real progress, cancel work and inspect recent local history.
  SQLite preserves completed runs across server restarts.
- Download a self-contained HTML report with embedded screenshots, a CSV summary
  and structured JSON. Interrupted/cancelled work is explicitly marked partial.

This version accepts **only three controlled local fixture URLs**. Selectors,
analytics cookie names and the collector route are configured for those fixtures.
It demonstrates the full observation workflow; it does not scan arbitrary websites
or issue a legal/GDPR compliance verdict. No API keys, paid accounts or external
analytics services are required.

## Run locally

Verified on macOS / Apple Silicon with Python 3.13.7 and Node.js 26.7.0. The process
lock uses POSIX `fcntl`; Windows is not supported. Linux browser execution has not
been qualified by the local verification described here.

```bash
git clone https://github.com/SemmAlexx/consent-observatory.git
cd consent-observatory
python3.13 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
.venv/bin/python -m playwright install chromium
npm --prefix frontend ci
npm --prefix frontend run build
.venv/bin/python -m auditpilot
```

Open **http://127.0.0.1:8788**, then choose **Run first audit**. Installation downloads
dependencies and Chromium; audit runs stay on the local server. Browser sandboxing
is enabled. Use a host that can launch Chromium normally.

The service binds to `127.0.0.1` and stores runtime data in `.auditpilot/` (ignored
by Git). Stop with Ctrl+C; restart the same command to retain history. Use
`--port 8790 --data-dir .auditpilot-other` for a separate workspace. Run one server
per data directory, without multiple Uvicorn workers. The frontend is built once
and served by FastAPI, so no second development server is required.

## See the actual result

| Controlled scenario | Observed result | Interpretation |
| --- | --- | --- |
| Consent-gated | Analytics appears after accept; none observed before/reject | Matched configured pattern |
| Early signal | Analytics appears before choice; cookie remains after rejection | Needs review |
| Unresponsive choices | Buttons produce no observable change | Inconclusive |

A remaining cookie after rejection is distinct from a new network request. The UI
and exports preserve that distinction. Short observation windows are **500 ms before
choice and 350 ms after**; delayed behavior beyond them is outside the observation.

- [Walk through the demo and screenshots](docs/DEMO.md)
- [Download the actual self-contained HTML report](docs/sample-report/report.html)
  (download the file and open locally; GitHub displays its source)
- [CSV summary](docs/sample-report/report.csv) · [JSON evidence](docs/sample-report/results.json)
- [Architecture and API boundaries](docs/ARCHITECTURE.md)
- [Verification record](docs/VERIFICATION.md) · [Dependency/license inventory](docs/THIRD_PARTY.md)

The sample is a real local browser run against the synthetic “Morrow” fixtures,
with no real products, customers or transactions. Stored evidence excludes cookie
and storage **values**, request headers/bodies and URL queries/fragments. Screenshots
capture the synthetic page itself; this exclusion is not a generic image-redaction
system.

## Verify a checkout

```bash
.venv/bin/python -m pytest -q
npm --prefix frontend run check
npm --prefix frontend run build
.venv/bin/python -m pytest -q -m integration
cd frontend
npx playwright install chromium
npm run test:e2e
```

The first command runs contract checks without launching a browser. The integration
test launches a real server/Chromium and verifies recovery after process restart.
Frontend tests start their own backend at port 8899 and use the root `.venv`.
Avoid running them alongside a server already on that port. Recorded results:
**15 contract checks, 1 native integration scenario and 10 browser scenarios passed**.

## Scope and limits

This is a single-user, loopback-only demo with no authentication or hosted service.
It does not include general CMP discovery, legal rule sets, geolocation testing,
third-party cookie policy coverage or physical-device certification. The history
API returns the most recent 30 runs; files remain in the local data directory.
At most three queued/running runs are accepted, with one browser worker. Cancellation
is cooperative; it can wait for an in-progress navigation (bounded at eight seconds).
On restart unfinished work becomes interrupted and is never silently replayed.

## License

Original source and synthetic demonstration assets: [MIT](LICENSE).
Third-party dependencies retain their respective licenses. Chromium is installed
separately through Playwright and is not included in this repository.
