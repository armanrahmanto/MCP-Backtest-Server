import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from mcp_backtest import server

class RegistryAPITests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name,value in (("BASE",Path(tmp.name)),("data_catalog",lambda:[{"key":"fixture"}])):
            p = patch.object(server,name,value)
            p.start()
            self.addCleanup(p.stop)
        self.key = dict(category="strategy",algorithm="demo",version="1")
        self.source = "def research(data, params): return params"

    def test_registered_queue_matches_direct(self):
        entry = server.algorithm_register(**self.key,source=self.source)
        self.assertEqual(server.algorithm_get(**self.key)["source"],self.source)
        self.assertEqual(server.algorithm_list(category="strategy")[0]["source_sha256"],entry["source_sha256"])
        args = dict(dataset="fixture",params={"lot":0.01},timeout_seconds=300,**self.key)
        a = server.research_run_registered(**args)
        b = server.research_run(**args,source=self.source)
        self.assertEqual(server.result_get(a["job_id"])["payload"],server.result_get(b["job_id"])["payload"])

    def test_reject_without_queue(self):
        with self.assertRaises(KeyError):
            server.research_run_registered(dataset="fixture",**self.key)
        server.algorithm_register(**self.key,source=self.source)
        with self.assertRaises(ValueError):
            server.research_run_registered(dataset="missing",**self.key)
        with self.assertRaises(ValueError):
            server.research_run_registered(dataset="fixture",timeout_seconds=1,**self.key)
        self.assertEqual(server.research_list(),[])
