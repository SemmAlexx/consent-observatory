# Consent Observatory · experiment workspace design QA

final result: passed

## Reference and paired review

The autonomous reference is `docs/design/selected-concept.png` (1487 × 1058). Both `comparison-final.jpg` and `comparison-focused.jpg` pair it with the actual current application at the same unscaled CSS width. Native review preserved the black horizontal navigation, white experiment surface, magenta selected states, compact target selection, left target register and right browser evidence. The results start at y231, versus reference y239; the right evidence column begins at x389, versus reference x387.

The generated concept contains an unsupported fourth target and an inconsistent percentage. The real product has exactly three controlled fixtures, so those invented data are omitted. All actual 1280 × 900 browser PNGs remain complete, including the consent banner; the concept's shorter fixture image is not substituted or used to crop away evidence. The actual evidence section is consequently taller than the concept and scrolls with the page. Existing synthetic fixture artwork remains part of its real browser screenshot. CSV import, sample download, run outcomes, controlled-scope context and local-state status remain available. These intentional data/height differences and small typography differences are P3; no P0/P1/P2 issue remains in the inspected screens.

## Actual native behavior

Ran all three actual local targets through six independent sandboxed Chromium sessions. The gated fixture matched the configured pattern; the early-signal fixture needed review; the unresponsive controls were inconclusive. Gated observations were checked in the UI: before choice 1 cookie / 0 analytics / 0 signal requests / banner visible; after accept 3 / 1 / 1 / banner hidden; independent after reject 2 / 0 / 0 / banner hidden. The early-signal rejection state retained one analytics cookie while showing zero new known signal requests. The UI correctly avoids treating the remaining cookie as proof of a new request. Unresponsive controls retained a visible banner and disclosed missing verified effects.

Inspected cookie metadata, network metadata and storage key names; no cookie/storage values are shown. Reload retained the completed run. All three sections passed native 320/390/768/1440 layout checks (12 combinations), plus selected inconclusive evidence/storage at 320, without document overflow. Final native browser warning/error logs were empty.

15 contract tests and the separate actual-browser/restart integration test passed. The integration checks all 12 PNG signatures, independent contexts, value/query exclusions, real exports, completed history after restart, partial active work and queued work interrupted without silent replay. Production build passed. Full current Chromium UI regression is required before publication; its sandbox remains enabled on the compatible Ubuntu 22.04 runner.

## Exports and public materials

Actual current HTTP downloads were inspected: HTML 1,383,915 bytes with embedded PNGs, CSV 1,306 bytes and JSON 20,223 bytes. JSON retained all three actual target statuses and cookie metadata without values. All three exports excluded the synthetic secret-value/query markers. The JSON schema is the existing run/results schema, not a fabricated branded payload.

The public experiment record uses actual current captures and an explicitly synthetic, observed-state comparison table. Native public checks passed at 320/390/768/1440: all images loaded, no document overflow, copied-command confirmation visible and no browser warning/error logs. Historical AuditPilot 1.0 recording is labelled with the former name/interface. The generated image is only a design reference. Phosphor React 2.1.10 (MIT) and its exact lock inventory replace handcrafted application icons; original controlled fixture artwork remains unchanged apart from the visible product name.

## Bounded purpose

Three controlled local fixture URLs, one local operator and short observation windows. No arbitrary-site scanner, legal compliance verdict, public backend or production authentication is claimed. Runtime databases, browser binaries, private evidence directories and build outputs are excluded from publication.
