# Consent Observatory 1.0 — user guide

A local browser-observation tool that runs controlled consent scenarios, preserves independent accept/reject evidence and exports actual reports.

## Install and start

Requirements: Node.js 26.7+ and npm 11+, Python 3.13. Use the source ZIP from the release, or clone the repository. Open a terminal in that project directory.

```sh
node scripts/product.mjs check
node scripts/product.mjs install
node scripts/product.mjs start
```

Open **http://127.0.0.1:8788**. The installer restores the committed dependency locks and builds the original frontend/backend; it does not replace the backend with a browser simulation. First installation needs internet access. No paid provider account or runtime API key is required for the included synthetic examples. The launcher does not install or modify system-wide PostgreSQL/.NET services. Existing occupied ports are refused by the owned stack.

Use PRODUCT_PYTHON to select an installed Python 3.13 executable. The original detailed setup route remains in the root README. Supported/verified operating-system conditions are described in [VERIFICATION.md](VERIFICATION.md).

## Access

No account, provider key or external analytics is needed. The host must permit normal sandboxed Chromium execution.

## Complete the workflow

1. Choose from three bundled controlled local consent fixtures.
2. Run actual Chromium observations before choice and in separate accept/reject contexts.
3. Inspect captured screenshots, cookie metadata, storage key names and network metadata.
4. Reopen run history or download the self-contained HTML, CSV and JSON evidence.

## Stop, keep and recover work

Use Ctrl-C in the terminal that owns the app. Runs persist in the private .auditpilot directory. Keep it after stopping the app, or export the actual self-contained reports. Interrupted work remains partial and is not silently replayed.

Retain private state outside Git and public releases. Do not delete or replace it to fix a startup error. Read the visible error, confirm required versions and free ports, then retry. The launcher never automatically resets a working database. After a crash, follow the existing recovery semantics in the root README and architecture record.

## Release boundary

Only the three local fixture URLs are supported. This observes configured behavior; it does not scan arbitrary websites or issue a legal/GDPR compliance verdict. One local operator, short observation windows and no authentication.

This is an original self-initiated product developed with AI assistance. Public examples are synthetic. No customer deployment, paid contract, customer usage or commercial outcome is claimed.

## Evidence and handover

[15 contract checks, one native browser/restart scenario and 10 Chromium workflows](VERIFICATION.md) are described with their actual conditions and limits. The public release walkthrough presents actual captures and a real local recording. It is separate from the locally installed application.

Read [release scope](RELEASE_SCOPE.md), [architecture](ARCHITECTURE.md), the root README and SECURITY.md before adapting the product to other environments. Application code and original synthetic examples use MIT; third-party packages keep their upstream licenses and notices.

## Current 1.2 release

**Consent Observatory 1.2.0** uses a distinct working interface: Experiment workspace: independent choice sessions, complete browser captures and bounded findings. Current captures come from the actual local application. [Paired design QA](../design-qa.md) and [implementation CI](https://github.com/SemmAlexx/consent-observatory/actions/runs/48829869134) record the observations; the original verification below remains historical evidence. The retained 1.0 video shows the earlier name/interface.

15 domain/contract checks and 10 browser scenarios passed on the implementation commit, plus 1 separate native integration check. Only the three local fixture URLs are supported. This observes configured behavior; it does not scan arbitrary websites or issue a legal/GDPR compliance verdict. One local operator, short observation windows and no authentication.
