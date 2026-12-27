"""Immutable, explicitly registered research sources in the existing job database."""
import hashlib
import time

class AlgorithmRegistry:
    def __init__(self, store):
        self.store = store
        with store.connection() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS algorithms (
                category TEXT NOT NULL, algorithm TEXT NOT NULL, version TEXT NOT NULL,
                source TEXT NOT NULL, source_sha256 TEXT NOT NULL, created REAL NOT NULL,
                PRIMARY KEY(category,algorithm,version))""")

    def register(self, category, algorithm, version, source):
        key = (category, algorithm, version)
        if any(not isinstance(x,str) or not x.strip() or len(x)>128 for x in key):
            raise ValueError("Invalid algorithm identity")
        if not isinstance(source,str) or not source.strip() or len(source.encode())>65536:
            raise ValueError("Source must contain 1–65536 bytes")
        digest = hashlib.sha256(source.encode()).hexdigest()
        with self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT source,source_sha256 FROM algorithms WHERE category=? AND algorithm=? AND version=?",key).fetchone()
            if row is None:
                db.execute("INSERT INTO algorithms VALUES(?,?,?,?,?,?)",(*key,source,digest,time.time()))
            elif row["source"] != source or row["source_sha256"] != digest:
                raise ValueError("Version conflict; register a new version")
        return {"category":category,"algorithm":algorithm,"version":version,"source_sha256":digest}

    def get(self, category, algorithm, version):
        with self.store.connection() as db:
            row = db.execute("SELECT * FROM algorithms WHERE category=? AND algorithm=? AND version=?",(category,algorithm,version)).fetchone()
        if row is None:
            raise KeyError((category,algorithm,version))
        if hashlib.sha256(row["source"].encode()).hexdigest() != row["source_sha256"]:
            raise ValueError("Registered source integrity failure")
        return dict(row)

    def list(self, category=None, algorithm=None, limit=20, offset=0):
        if not 1<=limit<=100 or offset<0:
            raise ValueError("Invalid pagination")
        sql = "SELECT category,algorithm,version,source_sha256,created FROM algorithms WHERE 1=1"
        args = []
        for field,value in (("category",category),("algorithm",algorithm)):
            if value is not None:
                sql += f" AND {field}=?"
                args.append(value)
        with self.store.connection() as db:
            return [dict(r) for r in db.execute(sql+" ORDER BY category,algorithm,version LIMIT ? OFFSET ?",(*args,limit,offset))]
