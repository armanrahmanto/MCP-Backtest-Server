import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from mcp_backtest.execution import Broker, MarginSpec
from mcp_backtest.jobs.store import JobStore
from mcp_backtest.reporting import reporting_result
from mcp_backtest.reporting.result import MAX_RESULT_BYTES
from mcp_backtest.research.signal_analysis import analyze_signals


class ReportingIntegrationTests(unittest.TestCase):
    def test_golden_legacy_summary(self):
        b=Broker(1000,1,1,1,.5,record_trades=True,record_account=True)
        b.bar(100,100,100,100,timestamp=0)
        t=b.send(1,"market",1)
        b.bar(105,105,105,105,timestamp=60)
        b.close(t)
        t=b.send(1,"market",1)
        b.bar(104,104,104,104,timestamp=120)
        b.close(t)
        expected=dict(schema_version=1,initial_balance=1000,balance=1000,equity=1000,
                      trades=2,wins=1,losses=1,breakeven=0,gross_profit=3,gross_loss=3,
                      net_profit=0,profit_factor=1,win_rate=50,expected_payoff=0,drawdown=3.5,
                      open_positions=0,pending_orders=0,drawdown_model="marked_equity_not_intrabar")
        self.assertEqual(b.summary(),expected)
        self.assertEqual(b.closed,[(1,101,105,3),(2,106,104,-3)])
        out=reporting_result(b)
        r=out.pop("reporting")
        self.assertEqual(out,expected)
        self.assertEqual(r["statistics"]["realized_roi_pct"],0)
        self.assertEqual(sum(t["net_pnl"] for t in r["trades"]["details"]),0)
        self.assertEqual(r["account"]["equity"]["max_drawdown"],3.5)
        self.assertEqual(b.summary(),expected)

    def test_budget_and_persistent_envelope(self):
        b=Broker(10000,.2,.01,1,margin_spec=MarginSpec(100,100),
                 record_trades=True,record_account=True)
        b.bar(100,100,100,100,timestamp=0)
        for i in range(110):
            t=b.send(1,"limit",.01,90,signal="😀"*128)
            b.cancel(t)
            t=b.send(1,"market",.01,signal="😀"*128)
            b.bar(100,102,98,101,timestamp=i*60+60)
            b.close(t)
        for i in range(110,1200):
            b.bar(100,100,100,100,timestamp=i*60+60)
        n=300
        d=dict(timestamp=np.arange(n)*60,open=np.full(n,100.),high=np.full(n,102.),
               low=np.full(n,98.),close=np.full(n,101.))
        sig=np.zeros(n)
        sig[::3]=1
        signal=analyze_signals(d,sig,spread=.2,tp=1,sl=1,filter_mask=np.arange(n)%6==0)
        result=reporting_result(b,extra={"signal_analysis":signal})
        r=result["reporting"]
        self.assertEqual(len(r["trades"]["details"]),100)
        self.assertEqual(len(r["trades"]["events"]),100)
        self.assertLessEqual(r["curves"]["returned"],1000)
        self.assertEqual(r["statistics"]["trades"],110)
        self.assertLess(len(json.dumps(result,allow_nan=False).encode())+1,MAX_RESULT_BYTES)
        # Actual JobStore envelope including near-cap payload and Unicode-escaped result.
        with tempfile.TemporaryDirectory() as td:
            store=JobStore(Path(td)/"jobs.sqlite")
            job=store.submit("research",dict(source="#"+"x"*65000,params={"padding":"p"*195000}))
            store.claim()
            store.finish(job,result)
            envelope=store.get(job)
            self.assertLess(len(json.dumps(envelope,allow_nan=False).encode()),1048576)
            self.assertEqual(envelope["result"]["reporting"]["statistics"],r["statistics"])

        # Force trimming, then verify every aggregate survives.
        small=reporting_result(b,max_bytes=12000)["reporting"]
        self.assertEqual(small["statistics"],r["statistics"])
        self.assertEqual(small["account"],r["account"])
        self.assertEqual(small["trades"]["by_side"],r["trades"]["by_side"])
        self.assertTrue(small["trades"]["details_truncated"])
        self.assertTrue(small["trades"]["events_truncated"])
        self.assertEqual(small["curves"]["pinned"],r["curves"]["pinned"])
        self.assertEqual(small["curves"]["observations"],r["curves"]["observations"])
        self.assertLessEqual(small["curves"]["returned"],r["curves"]["returned"])
        with self.assertRaises(ValueError):
            reporting_result(b,max_bytes=100)
        with self.assertRaises(ValueError):
            reporting_result(b,extra={"net_profit":0})
