import base64
import csv
import html
import io
import json
import os
import tempfile


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".writing-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def csv_safe(value):
    text = str(value)
    if text.lstrip().startswith(("=", "+", "-", "@")) or text.startswith(("\t", "\r")):
        return "'" + text
    return text


def csv_report(run):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["run_status", "target", "target_status", "choice", "phase", "action", "cookies", "analytics_cookies", "signal_requests", "local_storage_keys", "banner_visible"])
    for target in run["results"]["targets"]:
        for choice in ["accept", "reject"]:
            branch = target["branches"].get(choice, {})
            for phase in ["before", "after"]:
                snapshot = branch.get(phase)
                row = [run["status"], target["name"], target["status"], choice, phase, branch.get("action", {}).get("status", "not_observed")]
                row += [snapshot["cookie_count"], snapshot["analytics_cookies"], snapshot["signal_requests"], " | ".join(snapshot["storage"]["localStorageKeys"]), snapshot["banner_visible"]] if snapshot else ["", "", "", "", ""]
                writer.writerow([csv_safe(value) for value in row])
    return output.getvalue().encode("utf-8-sig")


def html_report(run, directory):
    escape = lambda value: html.escape(str(value), quote=True)
    chunks = [f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'"><title>Consent Observatory report</title><style>body{{font:15px system-ui,sans-serif;color:#243335;background:#f4f6f2;margin:0;padding:40px}}main{{max-width:1050px;margin:auto}}h1{{font-size:38px;letter-spacing:-1.5px}}h2{{margin-top:40px}}p{{line-height:1.65}}section,article{{background:white;border:1px solid #dbe3d9;border-radius:12px;padding:22px;margin:16px 0}}table{{border-collapse:collapse;width:100%;font-size:12px}}td,th{{border-bottom:1px solid #e2e8df;padding:10px;text-align:left}}img{{max-width:100%;height:auto;border:1px solid #ddd;border-radius:8px}}.meta{{color:#677876}}.review{{color:#94620a}}.inconclusive{{color:#6e5fa3}}code{{overflow-wrap:anywhere}}details{{margin:18px 0}}.table{{overflow:auto}}</style></head><body><main><p class="meta">CONSENT OBSERVATORY / LOCAL OBSERVATION REPORT</p><h1>Consent behavior, with evidence.</h1><p><strong>Run status: {escape(run['status'])}</strong> · Created {escape(run['created_at'])}</p><p class="meta">Three controlled local fixtures. Cookies and storage values are excluded. This is a bounded technical observation, not a legal compliance verdict. Accept and reject use separate, fresh browser contexts.</p>''']
    if run["status"] != "completed":
        chunks.append(f"<section><strong>Partial audit.</strong> {escape(run.get('error') or 'The audit did not complete. Empty cells mean not observed, not zero.')}</section>")
    for target in run["results"]["targets"]:
        chunks.append(f"<section><h2>{escape(target['name'])}</h2><p>Status: <strong>{escape(target['status'])}</strong></p><p><code>{escape(target['url'])}</code></p>")
        for finding in target["findings"]:
            chunks.append(f"<p class=\"{escape(finding['level'])}\"><strong>{escape(finding['title'])}</strong><br>{escape(finding['detail'])}</p>")
        for choice, branch in target["branches"].items():
            chunks.append(f"<h3>{escape(choice.title())} flow</h3><p>Action: {escape(branch['action']['status'])}</p><div class=\"table\"><table><tr><th>Observation</th><th>Before</th><th>After</th></tr>")
            for label, key in [("Cookies", "cookie_count"), ("Known analytics cookies", "analytics_cookies"), ("Configured signal requests", "signal_requests"), ("Banner visible", "banner_visible")]:
                cells = [escape(branch.get(phase, {}).get(key)) if branch.get(phase) else "Not observed" for phase in ["before", "after"]]
                chunks.append(f"<tr><td>{label}</td><td>{cells[0]}</td><td>{cells[1]}</td></tr>")
            chunks.append("</table></div>")
            for phase in ["before", "after"]:
                snapshot = branch.get(phase)
                if snapshot:
                    names = ", ".join(cookie["name"] for cookie in snapshot["cookies"]) or "None observed"
                    chunks.append(f"<p><strong>{phase.title()} cookie names:</strong> {escape(names)}</p>")
                    path = directory / snapshot["screenshot"]
                    if path.is_file():
                        data = base64.b64encode(path.read_bytes()).decode("ascii")
                        chunks.append(f'<details><summary>{choice.title()} / {phase} screenshot</summary><img alt="Actual Chromium observation" src="data:image/png;base64,{data}"></details>')
        chunks.append("</section>")
    chunks.append("<p class=\"meta\">Source: Consent Observatory 1.2.0. Observations cover the configured fixture selectors, cookie names and collector route only. No arbitrary-site, legal or physical-device certification is claimed.</p></main></body></html>")
    return "".join(chunks).encode()


def write_reports(run, directory):
    atomic_write(directory / "results.json", json.dumps(run | {"reports_ready": True}, indent=2).encode())
    atomic_write(directory / "report.csv", csv_report(run))
    atomic_write(directory / "report.html", html_report(run, directory))
