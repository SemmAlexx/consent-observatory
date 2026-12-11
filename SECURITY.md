# Local demonstration boundaries

Consent Observatory 0.1 is a local, single-user demonstration. Keep its loopback binding and
the bundled target allowlist. It has no authentication and is not packaged as a
public audit service. Do not expose it through a public tunnel or reverse proxy
without designing and reviewing the missing deployment controls.

Runtime files live in the ignored `.auditpilot/` directory. The included sample
report contains only synthetic fixture observations. No credentials are needed.
The value exclusions described in the README apply to structured evidence;
screenshots show the page and are not automatically redacted.

If you discover a problem, avoid posting credentials, private data or a live
exploit payload in a public issue. Use GitHub's private vulnerability reporting
when enabled, or open a minimal issue requesting a private contact route.
