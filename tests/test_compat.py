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
