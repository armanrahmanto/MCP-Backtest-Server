import unittest
from mcp_backtest.execution import Broker

class ExecutionTests(unittest.TestCase):
    def broker(self):
        b=Broker(1000,1,1,1,0.5)
        b.bar(100,100,100,100)
        return b

    def test_pending(self):
        for side,kind,price in [(1,"stop",105),(-1,"stop",95),(1,"limit",95),(-1,"limit",105)]:
            b=self.broker()
            t=b.send(side,kind,1,price)
            b.bar(100,110,90,100)
            self.assertEqual(b.positions[t][1],price)
            b.close(t)
            self.assertAlmostEqual(b.balance,999+side*((100 if side==1 else 101)-price))

    def test_hedge_cost(self):
        b=self.broker()
        a=b.send(1,"market",1)
        z=b.send(-1,"market",1)
        self.assertEqual(len(b.positions),2)
        self.assertEqual(b.equity,997)
        b.close(a); b.close(z)
        self.assertEqual(b.balance,996)

    def test_gap_priority(self):
        b=self.broker()
        t=b.send(1,"market",1,sl=95,tp=105)
        b.bar(106,110,90,100)
        self.assertEqual(b.closed[-1][:3],(t,101,106))

    def test_ambiguous_entry(self):
        b=self.broker()
        t=b.send(1,"stop",1,105,95,108)
        b.bar(100,110,90,100)
        self.assertEqual(b.closed[-1][:3],(t,105,95))

    def test_symbol_constraints(self):
        b=Broker(1000,0.1,0.1,1,min_lot=0.01,max_lot=2,lot_step=0.01)
        b.bar(100,100,100,100)
        for lots,price in [(0.015,105),(3,105),(0.01,105.05)]:
            with self.assertRaises(ValueError): b.send(1,"stop",lots,price)
        self.assertIn(b.send(1,"stop",0.01,105),b.pending)

    def test_cancel(self):
        b=self.broker()
        t=b.send(1,"stop",1,105)
        b.cancel(t)
        b.bar(100,110,90,100)
        self.assertFalse(b.positions)

if __name__=="__main__":
    unittest.main()
