import json
import unittest

import numpy as np
from mcp_backtest.research.signal_analysis import analyze_signals


def data(rows):
    a=np.array(rows,dtype=float)
    return dict(timestamp=np.arange(len(a),dtype=np.int64)*60,
                open=a[:,0],high=a[:,1],low=a[:,2],close=a[:,3],volume=np.ones(len(a)))


class SignalAnalyzerTests(unittest.TestCase):
    def test_next_open_horizons_and_tail(self):
        d=data([(100,200,50,100),(110,115,108,114),(114,120,112,118),
                (120,121,114,115),(115,117,110,112),(112,112,112,112)])
        signals=np.array([1,0,-1,0,1,-1])
        original=signals.copy()
        result=analyze_signals(d,signals,horizons=(1,2,3),spread=1,
                               atr=[2,0,4,0,np.nan,0])
        self.assertEqual(result["signal_frequency"]["baseline"]["all"]["signals"],4)
        h1,h2,h3=[row["baseline"] for row in result["horizons"]]
        self.assertEqual((h1["all"]["valid"],h2["all"]["valid"],h3["all"]["valid"]),(3,2,2))
        self.assertEqual((h1["all"]["censored"],h2["all"]["censored"]),(1,2))
        self.assertEqual(h1["buy"]["raw_move"]["mean"],2)
        self.assertEqual(h1["sell"]["raw_move"]["mean"],5)
        self.assertEqual(h1["sell"]["cost_adjusted_move"]["mean"],4)
        self.assertAlmostEqual(h1["sell"]["cost_adjusted_return_pct"]["mean"],100*4/120)
        self.assertEqual(h2["buy"]["raw_mfe"]["max"],10)
        self.assertEqual(h2["buy"]["raw_mae"]["min"],-2)
        self.assertEqual(h2["buy"]["cost_adjusted_mae"]["min"],-3)
        self.assertEqual(h2["buy"]["cost_adjusted_mfe"]["max"],9)
        self.assertEqual(h2["buy"]["atr"]["mae"]["mean"],-1.5)
        self.assertEqual(h2["sell"]["atr"]["move"]["mean"],1.75)
        self.assertEqual(h1["buy"]["cost_adjusted_accuracy"]["losses"],1)
        np.testing.assert_array_equal(signals,original)
        json.dumps(result,allow_nan=False)

    def test_ambiguous_and_open_priority(self):
        d=data([(100,100,100,100),(100,106,94,100),
                (106,109,93,100),(100,106,94,100)])
        s=[1,0,0,0]
        row=analyze_signals(d,s,horizons=(1,2),tp=5,sl=5)["horizons"]
        for r in row:
            t=r["baseline"]["all"]["targets"]
            self.assertEqual((t["tp_hits"],t["sl_hits"],t["ambiguous"],t["first_tp"],t["first_sl"]),(1,1,1,0,0))
        d=data([(100,100,100,100),(100,101,99,100),(106,108,93,100)])
        for side in (1,-1):
            t=analyze_signals(d,[side,0,0],horizons=(2,),tp=5,sl=5)["horizons"][0]["baseline"]["all"]["targets"]
            self.assertEqual(t["ambiguous"],0)
            self.assertEqual(t["first_tp" if side==1 else "first_sl"],1)
            self.assertEqual(t["mean_candles_to_tp"],2)
        # Spread prevents a raw 5-unit favorable touch from meeting net target.
        d=data([(100,100,100,100),(100,105,99,104)])
        t=analyze_signals(d,[1,0],horizons=(1,),tp=5,spread=1)["horizons"][0]["baseline"]["all"]["targets"]
        self.assertEqual((t["tp_hits"],t["neither"],t["sl_hits"]),(0,1,None))

    def test_atr_targets_filter_and_flat(self):
        d=data([(100,100,100,100)]*5)
        r=analyze_signals(d,[1,-1,1,0,1],horizons=(1,2),atr=[2,np.nan,1,1,1],
                          tp=2,sl=1,target_unit="atr",filter_mask=[True,False,True,False,True])
        h=r["horizons"][0]
        self.assertEqual(r["filtered_out"],1)
        self.assertEqual(h["baseline"]["all"]["valid"],3)
        self.assertEqual(h["filtered"]["all"]["valid"],2)
        self.assertEqual(h["filtered"]["all"]["censored"],1)
        self.assertEqual(h["baseline"]["all"]["raw_accuracy"]["breakeven"],3)
        self.assertEqual(h["baseline"]["all"]["targets"]["unavailable"],1)
        self.assertEqual(h["filtered"]["all"]["targets"]["neither"],2)
        self.assertEqual(h["filtered"]["sell"]["cost_adjusted_move"]["mean"],None)
        d=data([(100,100,100,100),(100,104,99,104)])
        t=analyze_signals(d,[1,0],horizons=(1,),atr=[2,100],tp=2,target_unit="atr")["horizons"][0]["baseline"]["all"]["targets"]
        self.assertEqual(t["first_tp"],1)

    def test_prefix_invariance_and_split_isolation(self):
        d=data([(100+i,101+i,99+i,100+i) for i in range(10)])
        def causal(x):
            c=x["close"]
            return np.r_[0,np.sign(np.diff(c))]
        cut=6
        a=causal(d)
        altered={k:v.copy() for k,v in d.items()}
        for k in ("open","high","low","close"):
            altered[k][cut:]+=1000
        b=causal(altered)
        np.testing.assert_array_equal(a[:cut],b[:cut])
        prefix={k:v[:cut] for k,v in d.items()}
        np.testing.assert_array_equal(a[:cut],causal(prefix))
        x=analyze_signals(d,a,horizons=(1,4),end=cut)
        y=analyze_signals(altered,b,horizons=(1,4),end=cut)
        self.assertEqual(x,y)
        self.assertEqual(x,analyze_signals(prefix,causal(prefix),horizons=(1,4)))
        hold=analyze_signals(d,a,horizons=(1,),start=cut)
        self.assertEqual(hold["window"]["start"],cut)
        self.assertEqual(hold["horizons"][0]["baseline"]["all"]["valid"],3)

    def test_bounds_empty_and_alignment(self):
        d=data([(100,100,100,100)]*2)
        r=analyze_signals(d,[0,0],horizons=(1,256))
        self.assertEqual(r["horizons"][1]["baseline"]["all"]["valid"],0)
        self.assertIsNone(r["horizons"][0]["baseline"]["all"]["raw_accuracy"]["win_rate_pct"])
        for args in (dict(horizons=(257,)),dict(spread=-1),dict(tp=0),dict(filter_mask=[0,1]),
                     dict(atr=[1]),dict(start=2),dict(horizons=())):
            with self.assertRaises(ValueError):
                analyze_signals(d,[1,0],**args)
        with self.assertRaises(ValueError):
            analyze_signals(d,[2,0])
        with self.assertRaises(ValueError):
            analyze_signals(d,[1])
        dense=data([(100,100,100,100)]*100001)
        with self.assertRaisesRegex(ValueError,"Maximum 100000"):
            analyze_signals(dense,np.ones(100001),horizons=(1,))
