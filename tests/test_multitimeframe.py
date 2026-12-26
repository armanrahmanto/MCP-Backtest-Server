import unittest
import numpy as np

from mcp_backtest.execution import Broker, MarginSpec
from mcp_backtest.execution.multitimeframe import prepare_m1, execute_m1
from mcp_backtest.reporting import reporting_result


def data(times, rows=None):
    if rows is None:
        rows=[(100+i,102+i,99+i,101+i) for i in range(len(times))]
    a=np.asarray(rows,dtype=float)
    return dict(timestamp=np.asarray(times,dtype=np.int64),open=a[:,0],high=a[:,1],
                low=a[:,2],close=a[:,3],volume=np.ones(len(times)))


class MultiTimeframeTests(unittest.TestCase):
    def test_aggregation_and_gap(self):
        times=[60,120,180,240,300,360,480,600,660,720,780,840,900,960]
        p=prepare_m1(data(times),5)
        np.testing.assert_array_equal(p.candles["timestamp"],[300,600])
        np.testing.assert_array_equal(p.close_time,[600,900])
        np.testing.assert_array_equal(p.execution_index,[7,12])
        np.testing.assert_array_equal(p.minute_count,[3,5])
        np.testing.assert_array_equal(p.complete,[False,True])
        np.testing.assert_array_equal(p.candles["open"],[104,107])
        np.testing.assert_array_equal(p.candles["high"],[108,113])
        np.testing.assert_array_equal(p.candles["low"],[103,106])
        np.testing.assert_array_equal(p.candles["close"],[107,112])
        np.testing.assert_array_equal(p.candles["volume"],[3,5])
        self.assertEqual(p.excluded_buckets,2)
        self.assertEqual(p.gap_count,2)

    def test_prefix_and_next_available_open(self):
        times=[0,60,120,180,240,600,660,720,780,840]
        d=data(times)
        p=prepare_m1(d,5)
        prefix=prepare_m1({k:v[:5] for k,v in d.items()},5)
        for k in p.candles:
            np.testing.assert_array_equal(p.candles[k][:1],prefix.candles[k])
        altered={k:v.copy() for k,v in d.items()}
        for k in ("open","high","low","close"):
            altered[k][5:]+=1000
        q=prepare_m1(altered,5)
        for k in p.candles:
            np.testing.assert_array_equal(p.candles[k][:1],q.candles[k][:1])
        events=[]
        b=Broker(1000,0,1,1)
        result=execute_m1(b,p,[1,-1],lambda b,s,k,closed,ts: events.append((s,k,closed,ts,b.bid)))
        self.assertEqual(events,[(1,0,300,600,105)])
        self.assertEqual(result["censored_signals"],1)
        self.assertEqual(result["gap_delayed_signals"],1)

    def test_next_open_intraminute_and_reporting(self):
        d=data(list(range(0,420,60)),[(100,100,100,100)]*5+[(110,115,109,114),(114,114,114,114)])
        p=prepare_m1(d,5)
        for margin in (None,MarginSpec(10,1,mode="fixed",margin_per_lot=20)):
            b=Broker(1000,1,1,1,record_trades=True,record_account=True,margin_spec=margin)
            def signal(b,s,k,closed,ts):
                self.assertEqual((closed,ts,b.bid),(300,300,110))
                b.send(s,"market",1,sl=105,tp=113)
            meta=execute_m1(b,p,[1],signal)
            self.assertEqual(b.closed,[(1,111,113,2)])
            r=reporting_result(b,extra={"execution":meta})
            self.assertEqual(r["reporting"]["statistics"]["net_profit"],2)
            detail=r["reporting"]["trades"]["details"][0]
            self.assertEqual((detail["filled_at"],detail["exited_at"],detail["exit_reason"]),(300,300,"tp"))
            self.assertEqual(meta["execution_candles"],7)
            self.assertEqual(meta["excluded_boundary_buckets"],1)

    def test_open_pending_and_risk_before_callbacks(self):
        d=data([0,60,120,180],[(100,100,100,100),(100,104,99,102),(110,112,108,111),(111,111,111,111)])
        p=prepare_m1(d,1)
        b=Broker(1000,0,1,1)
        seen=[]
        def signal(b,s,k,closed,ts):
            if k==0:
                b.send(1,"stop",1,105)
            else:
                seen.append((ts,b.positions[1][1]))
        opens=[]
        execute_m1(b,p,[1,1,0,0],signal,on_minute_open=lambda b,i,ts: opens.append((ts,b.bid)))
        self.assertEqual(opens,[(0,100),(60,100),(120,110),(180,111)])
        self.assertEqual(seen,[(120,110)])
        self.assertEqual(len(b.positions),1)
        self.assertFalse(b.closed)  # no forced closure
        d=data([0,60,120],[(100,100,100,100),(100,100,100,100),(40,40,40,40)])
        b=Broker(100,0,1,1,margin_spec=MarginSpec(10,1,mode="fixed",margin_per_lot=20))
        def risk(b,s,k,closed,ts):
            if k==0:
                b.send(1,"market",2)
            else:
                self.assertTrue(b.account_ruin)
                self.assertEqual(b.send(1,"market",1),-1)
        execute_m1(b,prepare_m1(d,1),[1,1,0],risk)
        self.assertEqual(b.stop_out_count,1)

    def test_no_signal_matches_direct_engine(self):
        d=data([0,60,120,180,240,300])
        p=prepare_m1(d,1)
        self.assertTrue(all(np.array_equal(p.candles[k],d[k]) for k in d))
        for margin in (None,MarginSpec(10,1,mode="fixed",margin_per_lot=20)):
            a,b=[Broker(1000,0,1,1,margin_spec=margin) for _ in range(2)]
            for x in (a,b):
                x.bar(100,100,100,100,timestamp=-60)
                x.send(1,"market",1,tp=104)
            for ts,o,h,l,c in zip(*(d[k] for k in ("timestamp","open","high","low","close"))):
                a.bar(o,h,l,c,timestamp=int(ts))
            execute_m1(b,p,np.zeros(len(p.close_time)),lambda *_:self.fail("unexpected signal"))
            self.assertEqual(a.summary(),b.summary())
            self.assertEqual(a.closed,b.closed)

    def test_validation_and_empty_strategy(self):
        d=data([0,60])
        with self.assertRaises(ValueError):
            prepare_m1(d,3)
        for times in ([0,0],[0,61],[60,0]):
            with self.assertRaises(ValueError):
                prepare_m1(data(times),5)
        p=prepare_m1(d,15)
        self.assertEqual(len(p.close_time),0)
        b=Broker(1000,0,1,1)
        result=execute_m1(b,p,[],lambda *_:self.fail("unexpected signal"))
        self.assertEqual(result["execution_candles"],2)
        self.assertEqual(result["strategy_candles"],0)
        with self.assertRaises(ValueError):
            execute_m1(b,p,[1],lambda *_:None)
