import json
import unittest
from mcp_backtest.execution import Broker, MarginSpec


def broker(record=True, margin=False, balance=1000, spread=1, commission=.5):
    return Broker(balance,spread,1,1,commission,
        margin_spec=MarginSpec(10,1,mode="fixed",margin_per_lot=20) if margin else None,
        record_trades=record)


class RecorderTests(unittest.TestCase):
    def test_hedged_gross_excursions_and_fees(self):
        for margin in (False, True):
            results=[]
            for enabled in (False,True):
                b=broker(enabled,margin)
                b.bar(100,100,100,100,timestamp=0)
                buy=b.send(1,"market",1,signal="buy",atr=2)
                sell=b.send(-1,"market",1)
                b.bar(100,110,95,105,timestamp=60)
                b.close(buy)
                b.close(sell)
                results.append((b.summary(),b.closed))
            self.assertEqual(*results)
            r=b.trade_recorder.report()
            a,z=r["details"]
            self.assertEqual((a["gross_pnl"],a["net_pnl"],z["gross_pnl"],z["net_pnl"]),(4,3,-6,-7))
            self.assertEqual((a["entry_commission"],a["exit_commission"]),(.5,.5))
            self.assertEqual((a["mae_ticks"],a["mfe_ticks"],z["mae_ticks"],z["mfe_ticks"]),
                             (-6,9,-11,4) if margin else (-1,4,-6,0))
            self.assertEqual(a["mae_atr"],(-6 if margin else -1)/2)
            self.assertEqual(a["giveback_pnl"],5 if margin else 0)
            self.assertEqual(a["holding_seconds"],60)
            self.assertEqual(a["signal"],"buy")
            self.assertEqual(r["by_side"]["buy"]["wins"],1)
            self.assertEqual(r["by_side"]["sell"]["losses"],1)
            self.assertEqual(r["periods_utc"]["exit"]["month"]["1970-01"]["net_pnl"],-4)
            self.assertEqual(r["holding"]["mean_seconds"],60)
            self.assertEqual(r["closed_count"],2)
            json.dumps(r,allow_nan=False)

    def test_pending_same_bar_and_gap_exit(self):
        for enabled in (False,True):
            b=broker(enabled)
            b.bar(100,100,100,100,timestamp=0)
            b.send(1,"stop",1,105,95,108,atr=3)
            b.bar(100,110,90,100,timestamp=60)
            b.bar(100,200,10,100,timestamp=120)
            self.assertEqual(b.closed[0][:3],(1,105,95))
        r=b.trade_recorder.report()["details"][0]
        self.assertEqual((r["mae_ticks"],r["mfe_ticks"],r["exit_reason"]),(-10,0,"sl"))
        self.assertEqual((r["submitted_at"],r["filled_at"],r["exited_at"]),(0,60,60))
        self.assertLess(r["submitted_seq"],r["filled_seq"])
        self.assertLess(r["filled_seq"],r["exited_seq"])
        self.assertIsNone(r["mae_atr"])
        b=broker()
        b.bar(100,100,100,100)
        t=b.send(1,"market",1,sl=95,tp=105)
        b.bar(106,110,90,100)
        r=b.trade_recorder.report()["details"][0]
        self.assertEqual((r["ticket"],r["exit_price"],r["exit_reason"],r["mae_ticks"],r["mfe_ticks"]),(t,106,"tp",-1,5))
        self.assertIsNone(r["holding_seconds"])
        b=broker(margin=True,spread=0)
        b.bar(100,100,100,100,timestamp=0)
        b.send(1,"limit",1,90,sl=80)
        b.bar(70,120,30,75,timestamp=60)
        r=b.trade_recorder.report()["details"][0]
        self.assertEqual((r["entry_price"],r["exit_price"],r["mae_ticks"],r["mfe_ticks"],r["exit_reason"]),(70,70,0,0,"sl"))

    def test_risk_rejections_and_cancel(self):
        for ruin in (False,True):
            results=[]
            for enabled in (False,True):
                b=broker(enabled,True,100,0,0)
                b.bar(100,100,100,100,timestamp=0)
                self.assertEqual(b.send(1,"market",6),-1)
                b.send(1,"stop",6,110)
                b.bar(100,120,90,100,timestamp=60)
                t=b.send(1,"limit",1,90)
                b.cancel(t)
                b.send(1,"market",2)
                if ruin:
                    b.send(1,"limit",1,20)
                    b.bar(40,120,30,110,timestamp=120)
                    self.assertEqual(b.send(1,"market",1),-1)
                else:
                    b.bar(100,120,40,110,timestamp=120)
                results.append((b.summary(),b.closed,b.pending,b.positions))
            self.assertEqual(*results)
            r=b.trade_recorder.report()
            self.assertEqual(r["rejected_orders"],b.rejected_orders)
            self.assertEqual(r["cancelled_orders"],2 if ruin else 1)
            self.assertEqual(r["risk_closed_tickets"],b.stop_out_count)
            self.assertEqual(r["details"][0]["exit_reason"],"account_ruin" if ruin else "stop_out")
            self.assertAlmostEqual(r["details"][0]["mae_pnl"],r["details"][0]["gross_pnl"])

    def test_bounded_details_exact_aggregates(self):
        b=broker(spread=0,commission=0)
        b.bar(100,100,100,100)
        for _ in range(101):
            b.close(b.send(1,"market",1))
        r=b.trade_recorder.report()
        self.assertEqual((r["closed_count"],len(r["details"]),r["details_truncated"]),(101,100,True))
        self.assertEqual(r["by_side"]["buy"]["breakeven"],101)
        self.assertEqual(r["periods_utc"]["entry"]["hour"]["unknown"]["trades"],101)
        self.assertEqual(r["holding"]["count"],0)
        self.assertIsNone(r["holding"]["mean_seconds"])
        self.assertIsNone(r["details"][0]["exit_efficiency"])
        json.dumps(r,allow_nan=False)
