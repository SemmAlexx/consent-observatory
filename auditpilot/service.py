import logging
import queue
import threading
import fcntl
import os
from .engine import BrowserAuditor, AuditCancelled, AuditInterrupted, AuditError
from .reports import write_reports

log = logging.getLogger(__name__)


class AuditService:
    def __init__(self, settings, store):
        self.settings, self.store = settings, store
        self.queue = queue.Queue()
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self.loop, name="auditpilot-worker", daemon=True)
        self.lockfile = None

    def start(self):
        fd = os.open(self.settings.data_dir / ".instance.lock", os.O_CREAT | os.O_RDWR, 0o600)
        self.lockfile = os.fdopen(fd, "a")
        try:
            fcntl.flock(self.lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.lockfile.close()
            raise RuntimeError("This data directory is already owned by another Consent Observatory process.") from None
        try:
            self.store.recover()
            for run in self.store.unready():
                self.report(run["id"])
            self.thread.start()
        except Exception:
            self.lockfile.close()
            raise

    def stop(self):
        self.stopping.set()
        self.thread.join(timeout=15)
        if not self.thread.is_alive() and self.lockfile:
            self.lockfile.close()

    def enqueue(self, run_id):
        self.queue.put(run_id)

    def report(self, run_id):
        run = self.store.get(run_id)
        directory = self.settings.data_dir / "runs" / run_id
        write_reports(run, directory)
        self.store.ready(run_id)

    def loop(self):
        while not self.stopping.is_set():
            try:
                run_id = self.queue.get(timeout=0.1)
            except queue.Empty:
                continue
            try:
                if not self.store.start(run_id):
                    continue
                run = self.store.get(run_id)

                def check_stop():
                    if self.stopping.is_set():
                        raise AuditInterrupted()
                    if self.store.get(run_id)["cancel_requested"]:
                        raise AuditCancelled()

                BrowserAuditor(self.settings).run(run, self.settings.data_dir / "runs" / run_id, check_stop, lambda results, progress: self.store.update(run_id, results, progress))
                check_stop()
                self.store.finish(run_id, "completed")
            except AuditCancelled:
                self.store.finish(run_id, "cancelled", "Cancelled before all observations finished. Results are partial.")
            except AuditInterrupted:
                self.store.finish(run_id, "interrupted", "Service stopped before this audit finished.")
            except AuditError as error:
                self.store.finish(run_id, "failed", str(error))
            except Exception:
                log.exception("Audit failed: %s", run_id)
                self.store.finish(run_id, "failed", "An internal observation error occurred. Inspect the local server log.")
            finally:
                if self.store.get(run_id)["status"] in {"completed", "cancelled", "interrupted", "failed"}:
                    try:
                        self.report(run_id)
                    except Exception:
                        log.exception("Report generation failed: %s", run_id)
                        self.store.finish(run_id, "failed", "Evidence was collected, but report generation failed.")
                self.queue.task_done()
