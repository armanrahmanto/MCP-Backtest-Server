import contextlib
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from mcp_backtest.jobs.limits import validate_timeout
from mcp_backtest.jobs.worker import Worker
from mcp_backtest import server

class TimeoutTests(unittest.TestCase):
    def test_limits(self):
        for x in (10,120,1800):
            self.assertEqual(validate_timeout(x),x)
        for x in (9,1801,-1,None,True,10.0,"120"):
            with self.subTest(x=x), self.assertRaises(ValueError):
                validate_timeout(x)

    def test_api_persistence_and_default(self):
        store=Mock()
        store.submit.return_value="job"
        with patch.object(server,"store",return_value=store), patch.object(server,"data_catalog",return_value=[{"key":"d"}]):
            for params,expected in (({},120),({"timeout_seconds":300},300)):
                result=server.research_run("d","pass",**params)
                self.assertEqual(result["timeout_seconds"],expected)
                self.assertEqual(store.submit.call_args.args[1]["timeout_seconds"],expected)
            with self.assertRaises(ValueError):
                server.research_run("d","pass",timeout_seconds=1801)
            self.assertEqual(store.submit.call_count,2)

    def test_worker_override_and_legacy(self):
        with tempfile.TemporaryDirectory() as root:
            store=Mock()
            store.get.return_value={"cancel_requested":False}
            cache=Mock()
            cache.lease.side_effect=lambda _: contextlib.nullcontext("dataset")
            worker=Worker(store,cache,root)
            code="import json,sys; print(json.dumps(json.load(sys.stdin)['params']))"
            with patch("mcp_backtest.jobs.worker.command",return_value=[sys.executable,"-c",code]):
                for p in ({},{"timeout_seconds":1800}):
                    self.assertEqual(worker.research("id",{"dataset":"d","source":"pass","params":{"a":2},**p}),{"a":2})
            with self.assertRaises(ValueError):
                worker.research("id",{"dataset":"d","source":"pass","timeout_seconds":1801})

    def test_timeout_and_cancellation_kill(self):
        for cancelled,expected in ((False,TimeoutError),(True,RuntimeError)):
            with tempfile.TemporaryDirectory() as root:
                store=Mock()
                store.get.return_value={"cancel_requested":cancelled}
                cache=Mock()
                cache.lease.side_effect=lambda _: contextlib.nullcontext("dataset")
                worker=Worker(store,cache,root)
                proc=Mock()
                proc.poll.return_value=None
                proc.__enter__=Mock(return_value=proc)
                proc.__exit__=Mock(return_value=False)
                with patch("mcp_backtest.jobs.worker.command",return_value=["unused"]), patch("mcp_backtest.jobs.worker.subprocess.Popen",return_value=proc), patch("mcp_backtest.jobs.worker.time.monotonic",side_effect=[0,10]):
                    with self.assertRaises(expected):
                        worker.research("id",{"dataset":"d","source":"pass","timeout_seconds":10})
                proc.kill.assert_called_once()
                proc.wait.assert_called_once()

    def test_longer_limit_not_legacy_limit(self):
        with tempfile.TemporaryDirectory() as root:
            store=Mock()
            store.get.return_value={"cancel_requested":False}
            cache=Mock()
            cache.lease.side_effect=lambda _: contextlib.nullcontext("dataset")
            worker=Worker(store,cache,root)
            proc=Mock()
            proc.poll.side_effect=[None,None,None]
            proc.__enter__=Mock(return_value=proc)
            proc.__exit__=Mock(return_value=False)
            # At elapsed 121s, 300s job waits rather than failing; at 300s it times out.
            with patch("mcp_backtest.jobs.worker.command",return_value=["unused"]), patch("mcp_backtest.jobs.worker.subprocess.Popen",return_value=proc), patch("mcp_backtest.jobs.worker.time.monotonic",side_effect=[0,121,300]), patch("mcp_backtest.jobs.worker.time.sleep") as sleep:
                with self.assertRaises(TimeoutError):
                    worker.research("id",{"dataset":"d","source":"pass","timeout_seconds":300})
                sleep.assert_called_once()
            proc.kill.assert_called_once()
