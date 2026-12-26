# R1 Standard Statistics

Opt-in post-processing of legacy closed records, independent of Broker and candle execution.

```python
from mcp_backtest.reporting import standard_statistics

# After strategy completion, without closing any remaining position:
result = broker.summary()
result["reporting"] = {
    "schema_version": 1,
    "statistics": standard_statistics(broker.closed, broker.initial_balance),
}
```

Default Broker.summary() and Broker.closed remain unchanged. Input is an iterable of (ticket, entry, exit, net P/L) in modeled close order; no sorting, no mutation, one pass, constant auxiliary storage, no candle access. Monetary measures are in deposit currency and use closed net trade P/L, including modeled commissions. Legacy counts, gross_profit, gross_loss (positive magnitude), net_profit, profit_factor, win_rate (%) and expected_payoff are reproduced for reconciliation.

| Added metric | Definition |
|---|---|
| realized_roi_pct | 100 × closed net P/L / initial balance; not equity return |
| largest_win / largest_loss | Largest positive / most negative net trade |
| average_win / average_loss | Mean positive / mean negative trade, signed |
| average_win_loss_ratio | average_win / abs(average_loss) |
| max_consecutive_wins / losses | Longest same-sign streak by count |
| mean_consecutive_wins / losses | Number of trades of that sign / number of streaks of that sign |
| max_cumulative_win_streak / loss_streak | Most profitable / most negative same-sign streak by total amount, independent of longest count |

Zero P/L breaks a streak and remains in the win-rate and expected-payoff denominators. Missing-side largest/average/mean-streak and undefined ratios are null; absent streak maxima are zero. Empty realized ROI is zero for valid positive initial balance. Profit factor is null without losses, zero with only losses. Nonfinite P/L, nonpositive/nonfinite initial balance, or nonfinite output is rejected. No floating P/L or equity metrics are inferred; open positions remain open. Median and standard deviation are optional and deferred.

Validation: five focused new unit tests plus existing legacy summary regression (6/6 PASS, local Python 3.12). Source/test baseline matched Git object hashes before changes. Tests cover mixed and one-sided results, empty/zero results, count-vs-money streaks, strict JSON, invalid input/overflow, equality to legacy summary, and unchanged open position state. No data replay or production deployment. R5 performance/integration and R6 installed MCP acceptance remain pending.
