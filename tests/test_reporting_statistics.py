import json
import unittest

from mcp_backtest.execution import Broker
from mcp_backtest.reporting import standard_statistics


def stats(*profits):
    result = standard_statistics(((i, 0, 0, p) for i, p in enumerate(profits)), 100)
    json.dumps(result, allow_nan=False)
    return result


class StatisticsTests(unittest.TestCase):
    def test_mixed_distinct_streaks(self):
        s = stats(2, 2, 2, 0, 10, 10, -1, -1, -1, 0, -9, -8)
        self.assertEqual((s["trades"], s["wins"], s["losses"], s["breakeven"]), (12, 5, 5, 2))
        self.assertEqual((s["gross_profit"], s["gross_loss"], s["net_profit"]), (26, 20, 6))
        self.assertAlmostEqual(s["realized_roi_pct"], 6)
        self.assertEqual((s["largest_win"], s["largest_loss"]), (10, -9))
        self.assertEqual((s["average_win"], s["average_loss"]), (5.2, -4))
        self.assertAlmostEqual(s["average_win_loss_ratio"], 1.3)
        self.assertEqual((s["max_consecutive_wins"], s["max_consecutive_losses"]), (3, 3))
        self.assertEqual((s["mean_consecutive_wins"], s["mean_consecutive_losses"]), (2.5, 2.5))
        self.assertEqual((s["max_cumulative_win_streak"], s["max_cumulative_loss_streak"]), (20, -17))

    def test_empty_and_breakeven(self):
        for profits in ((), (0, 0)):
            s = stats(*profits)
            self.assertEqual(s["trades"], len(profits))
            self.assertEqual(s["breakeven"], len(profits))
            self.assertEqual(s["realized_roi_pct"], 0)
            self.assertEqual(s["max_consecutive_wins"], 0)
            self.assertEqual(s["max_consecutive_losses"], 0)
            for key in ("profit_factor", "average_win_loss_ratio", "largest_win",
                        "largest_loss", "average_win", "average_loss",
                        "mean_consecutive_wins", "mean_consecutive_losses"):
                self.assertIsNone(s[key])
            self.assertEqual(s["win_rate"], 0 if profits else None)
            self.assertEqual(s["expected_payoff"], 0 if profits else None)

    def test_one_sided(self):
        s = stats(2, 3, 0, 4)
        self.assertEqual((s["max_consecutive_wins"], s["max_cumulative_win_streak"]), (2, 5))
        self.assertEqual(s["mean_consecutive_wins"], 1.5)
        self.assertIsNone(s["profit_factor"])
        self.assertIsNone(s["average_loss"])
        s = stats(-2, -3, 0, -4)
        self.assertEqual((s["max_consecutive_losses"], s["max_cumulative_loss_streak"]), (2, -5))
        self.assertEqual(s["mean_consecutive_losses"], 1.5)
        self.assertEqual(s["profit_factor"], 0)
        self.assertIsNone(s["average_win"])
        self.assertIsNone(s["average_win_loss_ratio"])

    def test_legacy_golden_and_open_position(self):
        b = Broker(1000, 1, 1, 1, 0.5)
        b.bar(100, 100, 100, 100)
        t = b.send(1, "market", 1)
        b.bar(105, 105, 105, 105)
        b.close(t)
        t = b.send(1, "market", 1)
        b.bar(104, 104, 104, 104)
        b.close(t)
        b.send(1, "market", 1)
        before = b.summary()
        closed = list(b.closed)
        s = standard_statistics(b.closed, b.initial_balance)
        for key in ("trades", "wins", "losses", "breakeven", "gross_profit",
                    "gross_loss", "net_profit", "profit_factor", "win_rate", "expected_payoff"):
            self.assertEqual(s[key], before[key])
        self.assertEqual(s["realized_roi_pct"], 0)
        self.assertNotEqual(before["equity"], b.initial_balance)
        self.assertEqual(b.closed, closed)
        self.assertEqual(b.summary(), before)

    def test_invalid_input(self):
        for balance in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                standard_statistics([], balance)
        for pnl in (float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(ValueError):
                stats(pnl)
        with self.assertRaises(ValueError):
            stats(1e308, 1e308)
