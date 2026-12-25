import tempfile
import unittest
from pathlib import Path
from mcp_backtest.jobs.store import JobStore

class JobTest(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/"jobs.sqlite"
            s = JobStore(path)
            a = s.submit("research",{"period":12})
            b = s.submit("data_fetch",{})
            self.assertEqual(s.claim()["id"],a)
            self.assertIsNone(s.claim())
            s.progress(a,.5)
            s.progress(a,.2)
            self.assertEqual(s.get(a)["progress"],.5)
            self.assertEqual(s.finish(a,{"count":3})["status"],"completed")
            self.assertEqual(s.claim()["id"],b)
            s.cancel(b)
            self.assertEqual(s.finish(b)["status"],"cancelled")
            c = s.submit("research",{})
            s.claim()
            s = JobStore(path)
            self.assertEqual(s.recover(),1)
            self.assertEqual(s.get(c)["status"],"failed")
            d = s.submit("research",{})
            self.assertEqual(s.cancel(d)["status"],"cancelled")
            self.assertIsNone(s.claim())
