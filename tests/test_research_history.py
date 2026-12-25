import tempfile
import unittest
from pathlib import Path
from mcp_backtest.jobs.store import JobStore

class ResearchHistoryTests(unittest.TestCase):
    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            s=JobStore(Path(d)/"jobs.sqlite")
            a=s.submit("research",{"dataset":"A","algorithm":"dynamic","source":"secret"})
            s.submit("data_fetch",{})
            b=s.submit("research",{"dataset":"B"})
            self.assertEqual([r["id"] for r in s.research_list()],[b,a])
            self.assertEqual(s.research_list("A")[0]["id"],a)
            self.assertNotIn("source",s.research_list()[0])
            self.assertEqual(s.research_list(limit=1,offset=1)[0]["id"],a)
            with self.assertRaises(ValueError): s.research_list(limit=101)
