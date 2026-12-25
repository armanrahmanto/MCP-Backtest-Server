import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import pyarrow as pa
import pyarrow.parquet as pq
from mcp_backtest.data.cache import CandleCache

class CacheTest(unittest.TestCase):
    @patch('mcp_backtest.data.cache.shutil.disk_usage', return_value=SimpleNamespace(free=2_000_000_000))
    def test_eviction_and_lease(self, disk_usage):
        table = pa.table(dict(timestamp=[60,120],open=[1.,2.],high=[2.,3.],
                              low=[0.,1.],close=[1.5,2.5],volume=[1,2]))
        with tempfile.TemporaryDirectory() as root:
            cache = CandleCache(root)
            cache.put("a", table)
            size = cache.catalog()[0][1]
            cache.limit = size * 2
            cache.put("b", table)
            with cache.lease("a") as path:
                self.assertTrue(pq.read_table(path).equals(table))
                cache.put("c", table)
                self.assertEqual({r[0] for r in cache.catalog()}, {"a","c"})
                with cache.lease("c"):
                    with self.assertRaises(RuntimeError):
                        cache.put("d", table)
                with self.assertRaises(RuntimeError):
                    cache.put("a", table)
            cache.close()
            cache = CandleCache(root)
            self.assertEqual({r[0] for r in cache.catalog()}, {"a","c"})
            cache.close()

    @patch('mcp_backtest.data.cache.shutil.disk_usage', return_value=SimpleNamespace(free=0))
    def test_disk_reserve(self, disk_usage):
        table = pa.table(dict(timestamp=[60],open=[1.],high=[2.],
                              low=[0.],close=[1.5],volume=[1]))
        with tempfile.TemporaryDirectory() as root:
            cache = CandleCache(root)
            try:
                with self.assertRaisesRegex(RuntimeError, "Insufficient disk reserve"):
                    cache.put("a", table)
                self.assertEqual(cache.catalog(), [])
            finally:
                cache.close()
