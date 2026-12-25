"""Single-owner candle cache; lease datasets while reading."""
from contextlib import contextmanager
from pathlib import Path
import hashlib
import shutil
import sqlite3
import tempfile
import time
import threading

import pyarrow.parquet as pq
from .validation import validate_candles

class CandleCache:
    def __init__(self, root, max_bytes=5_000_000_000):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.limit = min(int(max_bytes), 5_000_000_000)
        if self.limit <= 0:
            raise ValueError("Invalid cache limit")
        self.lock = threading.RLock()
        self.active = {}
        self.db = sqlite3.connect(self.root / "catalog.sqlite", check_same_thread=False)
        self.db.execute("""CREATE TABLE IF NOT EXISTS datasets
            (id TEXT PRIMARY KEY, key TEXT NOT NULL, bytes INTEGER NOT NULL,
             candles INTEGER NOT NULL, start INTEGER NOT NULL,
             end INTEGER NOT NULL, accessed INTEGER NOT NULL)""")
        with self.db:
            for (id_,) in self.db.execute("SELECT id FROM datasets").fetchall():
                path = self._path(id_)
                try:
                    size = path.stat().st_size
                    recorded = self.db.execute("SELECT bytes FROM datasets WHERE id=?", (id_,)).fetchone()[0]
                    if size != recorded:
                        raise ValueError("Cache size mismatch")
                    if pq.ParquetFile(path).metadata.num_rows != self.db.execute(
                            "SELECT candles FROM datasets WHERE id=?", (id_,)).fetchone()[0]:
                        raise ValueError("Cache row mismatch")
                except (OSError, ValueError):
                    path.unlink(missing_ok=True)
                    self.db.execute("DELETE FROM datasets WHERE id=?", (id_,))
            known = {r[0] for r in self.db.execute("SELECT id FROM datasets")}
            for path in self.root.glob("*.parquet"):
                if path.stem not in known:
                    path.unlink()
            for path in self.root.glob("stage-*.tmp"):
                path.unlink()
            rows = self.db.execute("SELECT id,bytes FROM datasets ORDER BY accessed").fetchall()
            excess = sum(b for _, b in rows) - self.limit
            for id_, size in rows:
                if excess <= 0:
                    break
                self._path(id_).unlink(missing_ok=True)
                self.db.execute("DELETE FROM datasets WHERE id=?", (id_,))
                excess -= size

    def _path(self, id_):
        return self.root / (id_ + ".parquet")

    @staticmethod
    def _id(key):
        return hashlib.sha256(key.encode()).hexdigest()

    def catalog(self):
        with self.lock:
            return self.db.execute(
                "SELECT key,bytes,candles,start,end FROM datasets ORDER BY accessed DESC"
            ).fetchall()

    def put(self, key, table):
        meta = validate_candles(table)
        id_ = self._id(key)
        with self.lock:
            if self.active.get(id_):
                raise RuntimeError("Dataset in use")
            if shutil.disk_usage(self.root).free < 1_000_000_000 + table.nbytes * 2:
                raise RuntimeError("Insufficient disk reserve")
            with tempfile.NamedTemporaryFile(dir=self.root, prefix="stage-", suffix=".tmp", delete=False) as f:
                stage = Path(f.name)
            try:
                pq.write_table(table, stage, compression="zstd")
                size = stage.stat().st_size
                if size > self.limit:
                    raise ValueError("Dataset exceeds cache capacity")
                rows = self.db.execute(
                    "SELECT id,bytes FROM datasets WHERE id != ? ORDER BY accessed", (id_,)
                ).fetchall()
                excess = sum(b for _, b in rows) + size - self.limit
                victims = []
                for other, b in rows:
                    if excess <= 0:
                        break
                    if not self.active.get(other):
                        victims.append(other)
                        excess -= b
                if excess > 0:
                    raise RuntimeError("Insufficient unleased cache space")
                with self.db:
                    for other in victims:
                        self._path(other).unlink(missing_ok=True)
                        self.db.execute("DELETE FROM datasets WHERE id=?", (other,))
                    stage.replace(self._path(id_))
                    self.db.execute("INSERT OR REPLACE INTO datasets VALUES (?,?,?,?,?,?,?)",
                        (id_,key,size,meta["candles"],meta["start"],meta["end"],time.time_ns()))
                return meta
            finally:
                stage.unlink(missing_ok=True)

    @contextmanager
    def lease(self, key):
        id_ = self._id(key)
        with self.lock:
            path = self._path(id_)
            if not self.db.execute("SELECT 1 FROM datasets WHERE id=?", (id_,)).fetchone() or not path.is_file():
                raise KeyError(key)
            with self.db:
                self.db.execute("UPDATE datasets SET accessed=? WHERE id=?", (time.time_ns(),id_))
            self.active[id_] = self.active.get(id_,0)+1
        try:
            yield path
        finally:
            with self.lock:
                self.active[id_] -= 1
                if not self.active[id_]:
                    del self.active[id_]

    def close(self):
        with self.lock:
            if self.active:
                raise RuntimeError("Datasets still leased")
            self.db.close()
