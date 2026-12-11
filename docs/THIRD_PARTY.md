# Dependencies and licenses

Review date: **2026-12-10**. Original application code, controlled fixture content (including its existing CSS illustration) and demonstration captures were created for this project. The current application uses Phosphor React 2.1.10 icons under MIT. System fonts are not bundled. The generated concept under docs/design is labelled as a design target, not a browser observation. No source or assets from the private portfolio projects were copied.
The repository contains no stock photos, external fonts, vendored libraries or
browser binaries. Original files are covered by the root MIT license.

## Dependency review

- [Python inventory](python-dependencies.json): 25 exact locked runtime/test
  distributions, with installed package license metadata and project URLs.
- [Frontend inventory](frontend-dependencies.json): package-lock entries including
  optional platform packages, exact versions, dev/optional flags and license metadata.
- Python license expressions observed: MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0,
  PSF-2.0, MPL-2.0, and the alternatives/combinations recorded in the inventory.
- Frontend expressions observed: MIT, BSD-3-Clause, ISC, Apache-2.0 and MPL-2.0.
  `fsevents` is an optional development dependency under MPL-2.0. Python `certifi`
  is also MPL-2.0. Their licenses remain applicable; the root MIT license does not
  relicense third-party packages. This project does not modify their source.

Dependencies are downloaded separately by pip/npm; their license/notice files
remain in the installed distributions. `requirements.lock` includes verification
dependencies and hashes. `frontend/package-lock.json` pins the frontend graph.
Playwright installs Chromium separately, with its own bundled notices and terms.
Do not assume the application's MIT license covers Chromium or an assembled
redistribution of all dependencies.

## Advisory checks

[`pip-audit` result](verification/python-audit.json): 25 locked distributions,
**zero known vulnerabilities returned**. [`npm audit` result](verification/frontend-audit.json):
**zero advisories returned** for the locked graph. These are dated database checks,
not a guarantee of future absence of issues or a substitute for deployment review.

The inventory is a metadata/license review of the exact dependency graph, not a
legal opinion. No unknown license field was accepted in the reviewed inventories.

## Current 1.2 presentation

Current product screenshots are actual captures of original synthetic local workflows. Generated images under docs/design are labelled visual targets and are not product screenshots or browser evidence. System fonts are not redistributed. The only added locked package relative to the previous main release is Phosphor React 2.1.10 (MIT); other package versions remain unchanged. Original dependency licenses and notices remain applicable.
