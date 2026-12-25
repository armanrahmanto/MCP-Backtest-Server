import unittest
from mcp_backtest.execution import Broker

class SummaryTests(unittest.TestCase):
    def test_summary(self):
        b=Broker(1000,1,1,1,0.5)
        self.assertIsNone(b.summary()["profit_factor"])
        self.assertIsNone(b.summary()["win_rate"])
        b.bar(100,100,100,100)
        t=b.send(1,"market",1)
        b.bar(105,105,105,105); b.close(t)
        t=b.send(1,"market",1)
        b.bar(104,104,104,104); b.close(t)
        s=b.summary()
        self.assertEqual((s["trades"],s["wins"],s["losses"]),(2,1,1))
        self.assertEqual((s["gross_profit"],s["gross_loss"],s["net_profit"]),(3,3,0))
        self.assertEqual((s["profit_factor"],s["win_rate"],s["expected_payoff"]),(1,50,0))
        self.assertEqual(s["balance"],1000)
