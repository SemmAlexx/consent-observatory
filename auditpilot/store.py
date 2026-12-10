import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

TERMINAL = {"completed", "cancelled", "failed", "interrupted"}


def now():
    return datetime.now(timezone.utc).isoformat()


def mark_partial(results):
    for target in results["targets"]:
        if target["status"] == "running":
            observed = any(branch.get("before") or branch.get("after") for branch in target["branches"].values())
            target["status"] = "partial" if observed else "pending"


class BusyError(Exception):
    pass


class Store:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS runs (
                id TEXT PRIMARY KEY, status TEXT NOT NULL, created_at TEXT NOT NULL,
                finished_at TEXT, target_ids TEXT NOT NULL, progress TEXT NOT NULL,
                results TEXT NOT NULL, error TEXT, cancel_requested INTEGER NOT NULL DEFAULT 0,
                reports_ready INTEGER NOT NULL DEFAULT 0)""")
        self.path.chmod(0o600)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def decode(row):
        if row is None:
            return None
        result = dict(row)
        for name in ["target_ids", "progress", "results"]:
            result[name] = json.loads(result[name])
        result["cancel_requested"] = bool(result["cancel_requested"])
        result["reports_ready"] = bool(result["reports_ready"])
        return result

    def get(self, run_id):
        with self.connect() as db:
            return self.decode(db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone())

    def list(self, limit=30):
        with self.connect() as db:
            return [self.decode(row) for row in db.execute("SELECT * FROM runs ORDER BY created_at DESC LIMIT ?", (limit,))]

    def create(self, target_ids, results):
        run_id = "run_" + secrets.token_hex(12)
        progress = {"completed_branches": 0, "total_branches": len(target_ids) * 2, "step": "queued", "target_id": None, "choice": None}
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            active = db.execute("SELECT COUNT(*) FROM runs WHERE status IN ('queued','running')").fetchone()[0]
            if active >= 3:
                raise BusyError("At most three queued/running audits are allowed.")
            db.execute("INSERT INTO runs(id,status,created_at,target_ids,progress,results) VALUES(?,?,?,?,?,?)", (run_id, "queued", now(), json.dumps(target_ids), json.dumps(progress), json.dumps(results)))
        return self.get(run_id)

    def start(self, run_id):
        with self.connect() as db:
            return db.execute("UPDATE runs SET status='running' WHERE id=? AND status='queued'", (run_id,)).rowcount == 1

    def update(self, run_id, results, progress):
        with self.connect() as db:
            db.execute("UPDATE runs SET results=?, progress=? WHERE id=?", (json.dumps(results), json.dumps(progress), run_id))

    def finish(self, run_id, status, error=None):
        assert status in TERMINAL
        with self.connect() as db:
            row = db.execute("SELECT results, progress FROM runs WHERE id=?", (run_id,)).fetchone()
            results, progress = json.loads(row["results"]), json.loads(row["progress"])
            if status != "completed":
                mark_partial(results)
            progress["step"] = status
            db.execute("UPDATE runs SET status=?, finished_at=?, error=?, results=?, progress=? WHERE id=?", (status, now(), error, json.dumps(results), json.dumps(progress), run_id))

    def request_cancel(self, run_id):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status FROM runs WHERE id=?", (run_id,)).fetchone()
            if row is None or row[0] in TERMINAL:
                return None
            queued = row[0] == "queued"
            db.execute("UPDATE runs SET cancel_requested=1 WHERE id=?", (run_id,))
            if queued:
                db.execute("UPDATE runs SET status='cancelled', finished_at=? WHERE id=?", (now(), run_id))
        return self.get(run_id)

    def recover(self):
        with self.connect() as db:
            rows = db.execute("SELECT id,results,progress FROM runs WHERE status IN ('queued','running')").fetchall()
            for row in rows:
                results, progress = json.loads(row["results"]), json.loads(row["progress"])
                mark_partial(results)
                progress["step"] = "interrupted"
                db.execute("UPDATE runs SET status='interrupted', finished_at=?, error='Service stopped before this audit finished.', results=?, progress=? WHERE id=?", (now(), json.dumps(results), json.dumps(progress), row["id"]))

    def ready(self, run_id):
        with self.connect() as db:
            db.execute("UPDATE runs SET reports_ready=1 WHERE id=?", (run_id,))

    def unready(self):
        with self.connect() as db:
            return [self.decode(row) for row in db.execute("SELECT * FROM runs WHERE status IN ('completed','cancelled','failed','interrupted') AND reports_ready=0")]
