import json
import unittest

from mcp_backtest.execution import Broker, MarginSpec
from mcp_backtest.reporting.curves import AccountReporter


class AccountReportingTests(unittest.TestCase):
    def test_distinct_drawdowns_and_empty(self):
        r=AccountReporter(100)
        empty=r.report({"net_profit":0})
        self.assertEqual(empty["account"]["equity"]["final"],100)
        self.assertIsNone(empty["account"]["recovery_factor"])
        self.assertIsNone(empty["account"]["max_used_margin"])
        for balance,equity in ((80,60),(300,300),(225,210)):
            r.observe(balance,equity)
        a=r.report({"net_profit":125})["account"]
        self.assertEqual(a["equity"]["absolute_drawdown"],40)
        self.assertEqual(a["equity"]["max_drawdown"],90)
        self.assertEqual(a["equity"]["max_relative_drawdown_pct"],40)
        self.assertEqual(a["balance"]["max_drawdown"],75)
        self.assertEqual(a["balance"]["max_relative_drawdown_pct"],25)
        self.assertAlmostEqual(a["recovery_factor"],125/90)

    def test_margin_and_negative_equity(self):
        r=AccountReporter(100,True)
        r.begin_bar(60)
        r.observe(100,50,40)
        r.begin_bar(120)
        r.observe(100,-20,40,ruin=True)
        r.observe(-20,-20,0,risk_closed=True)
        res=r.report({"net_profit":-120,"rejected_orders":2,"stop_out_count":1,"account_ruin":True})
        a=res["account"]
        self.assertEqual(a["equity"]["max_relative_drawdown_pct"],120)
        self.assertEqual((a["max_used_margin"],a["min_free_margin"],a["min_margin_level"],a["max_deposit_load_pct"]),(40,-60,-50,80))
        self.assertEqual((a["first_stop_out_at"],a["first_ruin_at"]),(120,120))
        self.assertEqual(a["recovery_factor"],-1)
        json.dumps(res,allow_nan=False)

    def test_bounded_curve_exact_extrema_and_risk(self):
        r=AccountReporter(100,True)
        for i in range(1,5001):
            r.begin_bar(i)
            r.observe(100,250 if i==101 else -7 if i==199 else 100,20 if i==199 else 0,
                      risk_closed=1000<=i<1200,ruin=i==199)
        result=r.report({"net_profit":0})
        a,c=result["account"],result["curves"]
        self.assertEqual((a["equity"]["peak"],a["equity"]["minimum"],a["equity"]["max_drawdown"]),(250,-7,257))
        self.assertLessEqual(len(c["points"]),1000)
        self.assertTrue(c["truncated"])
        self.assertEqual(c["observations"],5001)
        self.assertEqual((c["points"][0][0],c["points"][-1][0]),(0,5000))
        self.assertIn(101,{p[0] for p in c["points"]})
        self.assertIn(199,{p[0] for p in c["points"]})
        self.assertIn(1000,{p[0] for p in c["points"]})
        self.assertEqual(c["risk_events"],201)
        self.assertGreater(c["risk_events_omitted"],0)
        self.assertEqual(c["risk_events_omitted"],201-sum(p[-2] or p[-1] for p in c["points"]))
        self.assertLess(len(json.dumps(result,allow_nan=False).encode()),1024*1024)

    def test_engine_equivalence_and_balance_events(self):
        for margin,ruin in ((False,False),(True,False),(True,True)):
            outcomes=[]
            for enabled in (False,True):
                b=Broker(100,0,1,1,commission=1,
                         margin_spec=MarginSpec(10,1,mode="fixed",margin_per_lot=20) if margin else None,
                         record_trades=enabled,record_account=enabled)
                b.bar(100,100,100,100,timestamp=0)
                if margin:
                    self.assertEqual(b.send(1,"market",6),-1)
                t=b.send(1,"market",2)
                b.bar(40,120,30,110,timestamp=60) if ruin else b.bar(100,110,40 if margin else 95,105,timestamp=60)
                if t in b.positions:
                    b.close(t)
                outcomes.append((b.summary(),b.closed,b.positions,b.pending))
            self.assertEqual(*outcomes)
            summary=b.summary()
            r=b.account_reporter.report(summary)
            a=r["account"]
            self.assertAlmostEqual(a["balance"]["final"],summary["balance"])
            self.assertAlmostEqual(a["equity"]["final"],summary["equity"])
            self.assertAlmostEqual(a["equity"]["max_drawdown"],summary["drawdown"])
            self.assertTrue(any(p[2]==98 and p[3] is None for p in r["curves"]["points"]))
            if margin:
                self.assertAlmostEqual(a["equity"]["minimum"],summary["min_equity"])
                self.assertEqual(a["stop_out_count"],summary["stop_out_count"])
                self.assertEqual(a["rejected_orders"],summary["rejected_orders"])
                self.assertEqual(a["first_stop_out_at"],60)
                self.assertEqual(a["first_ruin_at"],60 if ruin else None)
                self.assertEqual(a["account_ruin"],ruin)
            else:
                self.assertIsNone(a["min_margin_level"])
                self.assertIsNone(a["account_ruin"])
            json.dumps(r,allow_nan=False)
