"""SQLite queue for a single worker; each operation owns its connection."""
import json
import hashlib
import sqlite3
import time
import uuid
from contextlib import contextmanager

class JobStore:
    def __init__(self,path):
        self.path = str(path)
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL,
                status TEXT NOT NULL, progress REAL NOT NULL DEFAULT 0,
                created REAL NOT NULL, started REAL, finished REAL,
                result TEXT, error TEXT, cancel_requested INTEGER NOT NULL DEFAULT 0)""")

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path,timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def submit(self,kind,payload):
        if kind not in ("research","data_fetch"):
            raise ValueError("Unsupported job kind")
        if kind == "research":
            payload = dict(payload)
            payload["source_sha256"] = hashlib.sha256(payload.get("source","").encode()).hexdigest()
        encoded = json.dumps(payload,allow_nan=False)
        if len(encoded.encode()) > 262144:
            raise ValueError("Payload too large")
        id_ = uuid.uuid4().hex
        with self.connection() as db:
            db.execute("INSERT INTO jobs(id,kind,payload,status,created) VALUES(?,?,?,'queued',?)",
                       (id_,kind,encoded,time.time()))
        return id_

    def get(self,id_):
        with self.connection() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=?",(id_,)).fetchone()
        if row is None:
            raise KeyError(id_)
        job = dict(row)
        for field in ("payload","result"):
            if job[field] is not None:
                job[field] = json.loads(job[field])
        return job

    def claim(self):
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM jobs WHERE status='running'").fetchone():
                return None
            row = db.execute("SELECT id FROM jobs WHERE status='queued' ORDER BY created,id LIMIT 1").fetchone()
            if row is None:
                return None
            id_ = row["id"]
            db.execute("UPDATE jobs SET status='running',started=? WHERE id=?",(time.time(),id_))
        return self.get(id_)

    def progress(self,id_,value):
        if not 0 <= value < 1:
            raise ValueError("Progress must be in [0,1)")
        with self.connection() as db:
            db.execute("UPDATE jobs SET progress=max(progress,?) WHERE id=? AND status='running'",(value,id_))

    def cancel(self,id_):
        with self.connection() as db:
            db.execute("""UPDATE jobs SET cancel_requested=1,
                finished=CASE WHEN status='queued' THEN ? ELSE finished END,
                status=CASE WHEN status='queued' THEN 'cancelled' ELSE status END
                WHERE id=? AND status IN ('queued','running')""",(time.time(),id_))
        return self.get(id_)

    def finish(self,id_,result=None,error=None):
        encoded = json.dumps(result,allow_nan=False)
        if len(encoded.encode()) > 1048576:
            raise ValueError("Result summary too large")
        with self.connection() as db:
            cur = db.execute("""UPDATE jobs SET
                status=CASE WHEN cancel_requested=1 THEN 'cancelled' WHEN ? IS NOT NULL THEN 'failed' ELSE 'completed' END,
                progress=CASE WHEN cancel_requested=0 AND ? IS NULL THEN 1 ELSE progress END,
                result=CASE WHEN cancel_requested=0 AND ? IS NULL THEN ? ELSE NULL END,
                error=?,finished=? WHERE id=? AND status='running'""",
                (error,error,error,encoded,error,time.time(),id_))
            if cur.rowcount != 1:
                raise RuntimeError("Job not running")
        return self.get(id_)

    def recover(self):
        """Call only at exclusive worker startup."""
        with self.connection() as db:
            return db.execute("""UPDATE jobs SET status=CASE WHEN cancel_requested=1 THEN 'cancelled' ELSE 'failed' END,
                error='Worker interrupted',finished=? WHERE status='running'""",(time.time(),)).rowcount

    def research_list(self, dataset=None, limit=20, offset=0, category=None, algorithm=None):
        """Bounded history without source or large result payloads."""
        if not 1 <= limit <= 100 or offset < 0:
            raise ValueError("Invalid pagination")
        sql = """SELECT id,status,created,finished,
            json_extract(payload,'$.dataset') AS dataset,
            json_extract(payload,'$.algorithm') AS algorithm,
            json_extract(payload,'$.category') AS category,
            json_extract(payload,'$.version') AS version,
            json_extract(payload,'$.source_sha256') AS source_sha256
            FROM jobs WHERE kind='research'"""
        args = []
        if dataset is not None:
            sql += " AND json_extract(payload,'$.dataset')=?"
            args.append(dataset)
        for field,value in (("category",category),("algorithm",algorithm)):
            if value is not None:
                sql += f" AND json_extract(payload,'$.{field}')=?"
                args.append(value)
        with self.connection() as db:
            return [dict(r) for r in db.execute(sql+" ORDER BY created DESC,id DESC LIMIT ? OFFSET ?",(*args,limit,offset))]
