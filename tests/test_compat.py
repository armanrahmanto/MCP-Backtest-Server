import unittest
import numpy as np
from mcp_backtest.compat.series import at_shift, applied_price, Price
from mcp_backtest.compat.ma import moving_average, Method
from mcp_backtest.compat.oscillators import macd, osma, rsi
from mcp_backtest.compat.volatility import atr

class CompatibilityTest(unittest.TestCase):
    def test_reference(self):
        x = np.arange(1.,101.)
        self.assertEqual(at_shift(x,1,bar=5),5.)
        self.assertEqual(applied_price(x,x+2,x-1,x,Price.MEDIAN)[0],1.5)
        self.assertAlmostEqual(moving_average(x,3)[2],2.)
        self.assertAlmostEqual(moving_average(x,3,Method.LWMA)[2],14/6)
        self.assertAlmostEqual(moving_average(x,3,Method.EMA)[2],2.25)
        self.assertAlmostEqual(moving_average(x,3,Method.SMMA)[3],8/3)
        self.assertEqual(rsi(x)[14],100.)
        self.assertEqual(rsi(-x)[14],0.)
        self.assertEqual(rsi(np.ones(30))[14],50.)
        self.assertAlmostEqual(atr(x+1,x-1,x)[14],2.)
        main,line = macd(x)
        np.testing.assert_allclose(osma(x),main-line,equal_nan=True)
        for fn in (osma,rsi,lambda v: atr(v+1,v-1,v)):
            np.testing.assert_allclose(fn(x)[:60],fn(x[:60]),equal_nan=True)

    def test_market_and_trading(self):
        from mcp_backtest.compat.market import highest_bar, lowest_bar, stddev
        from mcp_backtest.compat.trading import normalize_price, normalize_lots, points_to_price, tick_pnl
        x = [1.,4.,2.,4.,0.,99.]
        self.assertEqual(highest_bar(x,4,bar=4),1)
        self.assertEqual(lowest_bar(x,4,bar=4),0)
        self.assertEqual(highest_bar(x,3,1,bar=4),1)
        with self.assertRaises(IndexError):
            highest_bar(x,6,bar=4)
        np.testing.assert_allclose(stddev([1.,2.,3.,4.],3)[2:],np.sqrt(2/3))
        self.assertEqual(normalize_price(10.123,.05,"down"),10.10)
        self.assertEqual(normalize_price(10.123,.05,"up"),10.15)
        self.assertEqual(normalize_lots(.127,.01,10,.01),.12)
        self.assertEqual(normalize_lots(.005,.01,10,.01),0.)
        self.assertEqual(normalize_lots(11,.01,10,.01),10.)
        self.assertEqual(points_to_price(20,.001),.02)
        self.assertEqual(tick_pnl(.10,2,.01,1),20.)

    def test_candle_state(self):
        from mcp_backtest.compat.candle import CandleState
        x = [10,20,30,999]
        active = CandleState(2,120,False,60)
        self.assertTrue(active.new_bar)
        self.assertEqual(active.closed_value(x),20)
        self.assertEqual(active.value(x),30)
        closed = CandleState(2,120,True,120)
        self.assertFalse(closed.new_bar)
        self.assertEqual(closed.closed_value(x),30)
        with self.assertRaises(IndexError):
            active.value(x,3)
