import tempfile
import unittest
from pathlib import Path
from mcp_backtest.jobs.store import JobStore
from mcp_backtest.research.registry import AlgorithmRegistry

class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = JobStore(Path(self.tmp.name)/"jobs.sqlite")
        self.registry = AlgorithmRegistry(self.store)
        self.key = ("strategy","qtrend","1")

    def test_persistence_and_idempotence(self):
        job = self.store.submit("research",{"source":"old"})
        first = self.registry.register(*self.key,"source")
        self.assertEqual(first,self.registry.register(*self.key,"source"))
        reopened = AlgorithmRegistry(JobStore(self.store.path))
        self.assertEqual(reopened.get(*self.key)["source"],"source")
        self.assertEqual(len(reopened.list()),1)
        self.assertEqual(self.store.get(job)["payload"]["source"],"old")

    def test_conflict_and_versions(self):
        self.registry.register(*self.key,"source")
        with self.assertRaises(ValueError):
            self.registry.register(*self.key,"different")
        self.registry.register("strategy","qtrend","2","different")
        self.assertEqual(self.registry.get(*self.key)["source"],"source")
        self.assertEqual(len(self.registry.list(algorithm="qtrend")),2)

    def test_validation_and_integrity(self):
        for source in (""," ","x"*65537):
            with self.assertRaises(ValueError):
                self.registry.register(*self.key,source)
        with self.assertRaises(ValueError):
            self.registry.register("","qtrend","1","source")
        with self.assertRaises(KeyError):
            self.registry.get(*self.key)
        self.registry.register(*self.key,"source")
        with self.store.connection() as db:
            db.execute("UPDATE algorithms SET source='corrupt'")
        with self.assertRaises(ValueError):
            self.registry.get(*self.key)

    def test_catalog(self):
        self.registry.register(*self.key,"source")
        self.registry.register("indicator","kvo","1","source")
        self.assertEqual(len(self.registry.list(category="indicator")),1)
        self.assertNotIn("source",self.registry.list()[0])
        self.assertEqual(self.registry.list(limit=1,offset=1)[0]["algorithm"],"qtrend")
        with self.assertRaises(ValueError):
            self.registry.list(limit=101)
