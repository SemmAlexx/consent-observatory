"""Real Chromium observations; consent choices always use fresh contexts."""
from datetime import datetime, timezone
from importlib.metadata import version
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, Error as PlaywrightError


class AuditCancelled(Exception):
    pass


class AuditInterrupted(Exception):
    pass


class AuditError(Exception):
    pass


def clean_url(url):
    parsed = urlsplit(url)
    if parsed.scheme not in ["http", "https"]:
        return f"{parsed.scheme}:<blocked>"
    host = parsed.hostname or "invalid-host"
    if ":" in host:
        host = f"[{host}]"
    try:
        port = f":{parsed.port}" if parsed.port else ""
    except ValueError:
        port = ""
    return f"{parsed.scheme}://{host}{port}{parsed.path}"


def allowed_request(url, origin):
    parsed = urlsplit(url)
    actual_origin = f"{parsed.scheme}://{parsed.netloc}"
    return actual_origin == origin and (parsed.path in ["/fixtures/gated", "/fixtures/early", "/fixtures/broken", "/signals/collect"])


def cookie_metadata(cookie):
    return {key: cookie[key] for key in ["name", "domain", "path", "httpOnly", "secure", "sameSite"]} | {"category": "analytics" if cookie["name"] == "ap_analytics" else "essential" if cookie["name"] in ["ap_demo_session", "ap_choice"] else "unclassified"}


def findings_for(target):
    findings = []
    for choice, branch in target["branches"].items():
        before, after = branch.get("before"), branch.get("after")
        if before and (before["analytics_cookies"] or before["signal_requests"]):
            if not any(item["code"] == "early_signal" for item in findings):
                findings.append({"code": "early_signal", "level": "review", "title": "Known signal observed before choice", "detail": "The fixture's configured analytics cookie or request was visible in a fresh baseline."})
        if choice == "reject" and after and after["analytics_cookies"]:
            findings.append({"code": "cookie_after_reject", "level": "review", "title": "Analytics cookie present after rejection", "detail": "The cookie was still observable. This alone does not prove a new request was sent after the click."})
        if choice == "reject" and after and after["signal_requests"]:
            findings.append({"code": "signal_after_reject", "level": "review", "title": "Configured signal observed after rejection", "detail": "A request to the fixture's configured collector occurred in the rejection observation window."})
        if choice == "accept" and after and not (after["analytics_cookies"] and after["signal_requests"]):
            findings.append({"code": "accept_signal_missing", "level": "inconclusive", "title": "Acceptance signal was not verified", "detail": "The configured fixture analytics cookie and collector request were not both observed after acceptance."})
        if branch.get("action", {}).get("status") in ["missing", "no_observable_change", "click_failed"]:
            findings.append({"code": "choice_" + choice, "level": "inconclusive", "title": f"{choice.title()} had no verified effect", "detail": "The configured control was missing, could not be clicked, or left the observed state unchanged."})
    return findings


def classify(target):
    levels = {item["level"] for item in target["findings"]}
    if "review" in levels:
        return "review"
    if "inconclusive" in levels:
        return "inconclusive"
    if all(target["branches"].get(choice, {}).get("after") for choice in ["accept", "reject"]):
        return "expected"
    return "running"


class BrowserAuditor:
    def __init__(self, settings):
        self.settings = settings

    def run(self, run, artifact_dir, check_stop, save):
        result = run["results"]
        progress = run["progress"]
        artifact_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        check_stop()
        with sync_playwright() as playwright:
            try:
                browser = playwright.chromium.launch(headless=True, chromium_sandbox=True)
            except PlaywrightError:
                raise AuditError("Chromium could not start. Install the matching browser with: python -m playwright install chromium.") from None
            result["environment"] = {"playwright": version("playwright"), "chromium": browser.version, "viewport": {"width": 1280, "height": 900}, "before_ms": self.settings.observe_ms, "after_ms": self.settings.after_ms}
            try:
                for target in result["targets"]:
                    check_stop()
                    target["status"] = "running"
                    for choice in ["accept", "reject"]:
                        check_stop()
                        progress.update(target_id=target["id"], choice=choice, step="observing")
                        branch = {"before": None, "after": None, "action": {"status": "pending"}}
                        target["branches"][choice] = branch
                        save(result, progress)
                        context = browser.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1, service_workers="block", accept_downloads=False)
                        events, blocked = [], []
                        phase = ["before"]

                        def guard(route):
                            if allowed_request(route.request.url, self.settings.origin):
                                route.continue_()
                            else:
                                blocked.append({"url": clean_url(route.request.url), "phase": phase[0]})
                                route.abort()

                        context.route("**/*", guard)
                        page = context.new_page()
                        page.on("request", lambda req: events.append({"url": clean_url(req.url), "method": req.method, "kind": req.resource_type, "phase": phase[0], "signal": urlsplit(req.url).path == "/signals/collect"}))
                        page.on("dialog", lambda dialog: dialog.dismiss())
                        try:
                            try:
                                response = page.goto(target["url"], wait_until="domcontentloaded", timeout=8000)
                            except PlaywrightError:
                                raise AuditError("A bundled target could not be loaded within the navigation deadline.") from None
                            if response is None or response.status >= 400:
                                raise AuditError("A bundled target returned an unsuccessful HTTP response.")
                            self.wait(page, self.settings.observe_ms, check_stop)
                            branch["before"] = self.snapshot(page, context, events, blocked, "before", target["id"], choice, artifact_dir)
                            save(result, progress)
                            check_stop()
                            progress["step"] = "choosing"
                            phase[0] = "after"
                            button = page.locator(f'[data-audit-action="{choice}"]')
                            if button.count() != 1:
                                branch["action"] = {"status": "missing"}
                            else:
                                try:
                                    button.click(timeout=2500)
                                    branch["action"] = {"status": "clicked"}
                                except PlaywrightError:
                                    branch["action"] = {"status": "click_failed"}
                            self.wait(page, self.settings.after_ms, check_stop)
                            branch["after"] = self.snapshot(page, context, events, blocked, "after", target["id"], choice, artifact_dir)
                            if branch["action"]["status"] == "clicked":
                                pre, post = branch["before"], branch["after"]
                                changed = pre["cookies"] != post["cookies"] or pre["storage"] != post["storage"] or pre["banner_visible"] != post["banner_visible"] or post["signal_requests"] > 0
                                branch["action"]["status"] = "observed_change" if changed else "no_observable_change"
                            progress["completed_branches"] += 1
                            target["findings"] = findings_for(target)
                            target["status"] = classify(target)
                            save(result, progress)
                        finally:
                            context.close()
                    target["findings"] = findings_for(target)
                    target["status"] = classify(target)
                    save(result, progress)
                progress["step"] = "finished"
                save(result, progress)
            finally:
                browser.close()

    @staticmethod
    def wait(page, milliseconds, check_stop):
        elapsed = 0
        while elapsed < milliseconds:
            check_stop()
            amount = min(100, milliseconds - elapsed)
            page.wait_for_timeout(amount)
            elapsed += amount

    @staticmethod
    def snapshot(page, context, events, blocked, phase, target_id, choice, artifact_dir):
        cookies = sorted([cookie_metadata(cookie) for cookie in context.cookies()], key=lambda item: item["name"])
        storage = page.evaluate("""() => ({localStorageKeys: Object.keys(localStorage).sort(), sessionStorageKeys: Object.keys(sessionStorage).sort()})""")
        network = [dict(item) for item in events if item["phase"] == phase]
        filename = f"{target_id}-{choice}-{phase}.png"
        page.screenshot(path=str(artifact_dir / filename), full_page=True, animations="disabled")
        return {"captured_at": datetime.now(timezone.utc).isoformat(), "cookies": cookies, "cookie_count": len(cookies), "analytics_cookies": sum(cookie["category"] == "analytics" for cookie in cookies), "storage": storage, "network": network, "signal_requests": sum(item["signal"] for item in network), "blocked_requests": [dict(item) for item in blocked if item["phase"] == phase], "banner_visible": page.locator('[data-audit-banner]').is_visible(), "screenshot": filename}
