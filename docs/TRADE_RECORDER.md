# R2 Trade Recorder and MAE/MFE

Opt-in, offline single-symbol OHLC. Default broker summary and closed tuples are unchanged.

```python
from mcp_backtest.execution import Broker
from mcp_backtest.reporting import standard_statistics

broker = Broker(1000, 0.2, 0.01, 1, record_trades=True)
broker.bar(100, 101, 99, 100, timestamp=1767225600)
ticket = broker.send(1, "market", 0.01, signal="example", atr=1.2)
broker.bar(100, 105, 98, 103, timestamp=1767225660)
broker.close(ticket)
result = broker.summary()
result["reporting"] = {
    "schema_version": 1,
    "statistics": standard_statistics(broker.closed, broker.initial_balance),
    "trades": broker.trade_recorder.report(),
}
```

Timestamp is optional UTC integer epoch seconds of the candle (not tick time). Known timestamps must be nondecreasing. Omitted timestamps are null; no inferred interval. Calls outside bar() use the last candle context. Submission/fill/exit sequence numbers order modeled events, not ticks; manual, SL, TP, stop-out and account-ruin closures are explicitly labeled. Rejected and cancelled valid orders are counted separately, including pending orders cleared at ruin. Invalid API arguments continue to raise, not count as broker rejections. A request rejected before ticket allocation has null ticket and no submitted-order metadata. The existing stop_out_count is a count of liquidated tickets, including ruin; risk_closed_tickets reconciles to it, not a count of distinct risk episodes.

## Excursions

- Observe the entry's implied executable exit quote (fixed spread), the actual modeled exit price, and existing mark quotes only during a position's lifetime. No pre-entry or post-exit high/low scanning. No change to fill, risk or exit policy. Legacy `sampled_entry_exit_close` is deliberately sampled-only: intra-candle highs and lows may have occurred without an observed mark. Margin `sampled_ohlc_adverse_first_path` uses existing modeled quotes, not reconstructed ticks or guaranteed worst case.
- Signed MAE <= 0 and MFE >= 0 measured against entry with a zero reference at fill; executable quote at fill typically adds adverse spread. Long uses bid, short ask. Gross excursion currency uses the same tick arithmetic as the engine, excludes commissions; tick excursion uses instrument tick_size (not broker points unless identical). Strict improvement updates time, ties retain first observed candle; zero reference retains fill time. Time-to-extreme and duration are candle timestamp differences or null.
- Per-trade gross P/L, entry and exit commission and net P/L match the actual modeled close and closed tuple. Exit efficiency = gross realized P/L / gross MFE if positive (can be negative for loss); giveback = gross MFE minus gross realized P/L. ATR is optional positive price-scale ATR supplied causally by the strategy at submission. Only market fills have ATR-normalized excursions because pending fill-time ATR is not available; pending submission ATR is retained but normalization null. Signal label optional, max 128 characters. The recorder cannot prove a caller supplied causal ATR or signal.
- Closed trade aggregation is exact over observed trades; buy/sell counts, signed net P/L, wins/losses/breakeven; holding count/mean/min/max only for known endpoints; exit reasons; cumulative/mean and extreme excursions. Entry cohort and realized exit timestamp UTC hour (0–23), weekday (Monday=0), and YYYY-MM buckets report closed count and net P/L; unknown timestamps use an explicit bucket. Open and pending counts separate; no silent forced close.
- First 100 closed details and first 100 rejection/cancellation events are returned independently, with truncation flags; all aggregates include every trade/event. Active and pending context stored only while needed. No additional candle replay or raw tick history, no bulk artifact export. Output is strict finite JSON; whole-job size and overhead acceptance remains R5. Disabled recorder allocates no recording state; only guarded event hooks. No new MCP endpoint, worker or external dependency.

## Validation and scope

Local pinned candidate Python 3.12: four focused recorder fixtures plus seven existing execution/summary tests PASS (11/11); existing account margin suite 9/9 PASS. Cases cover on/off equality, long/short, fees, gap/SL/TP, same-candle pending entry and exit, risk liquidation/rejection/cancel, missing timestamps, truncation and exact aggregates. No long-running dataset replay in R2. R5 performance and R6 external installed-module acceptance are pending. Native MT tick parity, broker point metadata, pending fill-time ATR, and event-level risk episode counts are not claimed.
