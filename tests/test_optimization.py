import unittest
from mcp_backtest.research.optimization import optimize

class OptimizationTest(unittest.TestCase):
    def test_holdout(self):
        calls=[]
        def research(data,p):
            calls.append((list(data["close"]),p["x"]))
            return {"net_profit":p["x"] if data["close"][0]==0 else -p["x"]}
        result=optimize(research,{"close":list(range(10))},{},{"x":[1,2]})
        self.assertEqual(result["best_params"],{"x":2})
        self.assertEqual(result["test"]["net_profit"],-2)
        self.assertEqual(calls,[(list(range(7)),1),(list(range(7)),2),(list(range(7)),2),([7,8,9],2)])
    def test_limits(self):
        data={"close":list(range(10))}
        for grid in ({},{"x":[]},{"x":list(range(33))}):
            with self.assertRaises(ValueError):
                optimize(lambda d,p: {},data,{},grid)
        with self.assertRaises(ValueError):
            optimize(lambda d,p: {"net_profit":float("nan")},data,{},{"x":[1]})
    def test_minimize(self):
        r=optimize(lambda d,p: {"loss":p["x"]},{"close":list(range(10))},{},{"x":[3,1]},metric="loss",maximize=False)
        self.assertEqual(r["best_params"],{"x":1})
