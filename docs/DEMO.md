# Demo walkthrough

These captures come from the working application using sandboxed Chromium, not
from a design mockup. All pages/data belong to the synthetic local fixture catalog.

1. Start the app using the root README. The first workspace is empty; no completed
   results are fabricated or preloaded.
2. Select all three targets and choose **Run first audit**. The queue/progress state
   comes from the API. A completed run should show one matched pattern, one review
   and one inconclusive result under the documented environment/windows.
3. Inspect **Early signal → After reject → Cookies**. `ap_analytics` remains present.
   Switch to **Network requests**: no new request was observed in the reject phase.
   The earlier signal and remaining cookie are separate observations.
4. Export HTML/CSV/JSON, reload the page and inspect the same run in **Run history**.
5. Download **Sample CSV**, import it, and select a subset. External URLs are rejected
   before any work is queued. Open **Fixture catalog** to inspect the actual pages.
6. Start another run and cancel it. Its partial evidence is retained. Stopping and
   restarting the server marks unfinished work interrupted without re-execution.

## Desktop evidence workspace

![Actual desktop evidence for the synthetic early-signal reject flow](images/evidence.png)

## Mobile layout

This is a Chromium viewport capture at 390 pixels, not a physical phone test.
The captured fixture remains a 1280 × 900 browser observation inside the mobile UI.

<img src="images/mobile.png" width="390" alt="Actual Consent Observatory responsive evidence workspace at a 390-pixel viewport">

## Saved sample

[HTML](sample-report/report.html), [CSV](sample-report/report.csv) and
[JSON](sample-report/results.json) are unmodified exports from the completed
browser test run. The HTML embeds all 12 PNG observations. The JSON references
the same PNGs, included alongside it. Local loopback URLs and actual timestamps
are intentionally retained; they are evidence provenance, not a hosted demo.
