# R3 Account Statistics & Curve

Opt-in via `Broker(..., record_account=True)`, independent of `record_trades`. No change to the default summary or order execution. Example after running a strategy (timestamps optional):

```python
from mcp_backtest.execution import Broker, MarginSpec
from mcp_backtest.reporting import standard_statistics

broker = Broker(1000, 0.2, 0.01, 1, margin_spec=MarginSpec(100,100),
                record_trades=True, record_account=True)
broker.bar(100,101,99,100,timestamp=1767225600)
ticket = broker.send(1,"market",0.01)
broker.bar(100,105,98,103,timestamp=1767225660)
broker.close(ticket)
result = broker.summary()
result["reporting"] = {
    "schema_version": 1,
    "statistics": standard_statistics(broker.closed,broker.initial_balance),
    "trades": broker.trade_recorder.report(),
    **broker.account_reporter.report(result),
}
```

## Exact observed statistics

- Separate balance and equity initial/final, running peak, minimum, absolute drawdown (max(0, initial minus minimum)), max nominal peak-to-trough drawdown and max relative drawdown percent. Relative = 100 × (running peak minus current) / running peak. Starting balance strictly positive, therefore running peak positive even after zero/negative equity; negative equity can produce >100% drawdown. Max nominal and relative are independent.
- Balance observed at every actual fill/close mutation (including entry commission). Equity observed only at existing engine marks and real risk snapshots before and after liquidation; no extra P/L calculation, speculative endpoint snapshot or reconstructed tick. In margin mode equity matches the arithmetic of existing risk snapshots. Portfolio-level observations can differ from individual trade excursions. Legacy equity is close-marked, not intrabar; intermediate legacy realized balance events do not fabricate equity. OHLC margin adverse-first is modeled, not native ticks.
- Recovery factor = realized net profit from unmodified summary / observed max equity DD, null for zero DD. Equity return includes floating P/L and costs; it is distinct from R1 realized ROI. Floating P/L is final equity minus final balance. No automatic close.
- With margin enabled: max used margin, min free margin, min margin level (100 × equity/used margin if used > 0, including negative values), max deposit load (100 × used margin/equity if positive equity, including zero load). Initial margin zero. No margin means all margin metrics, risk counters and ruin flag null. Existing rejected orders and stop-out ticket count copied from summary, including liquidation at ruin. First observed risk closure and ruin timestamps recorded at actual risk snapshots, null if unknown or absent; counters/flag distinguish absence from missing time. No new risk episode interpretation.

## Bounded structured curves

`report(summary)` returns `account` and `curves`; pass actual final Broker.summary(). Column-oriented metadata plus arrays of rows: sequence, UTC candle timestamp, balance, equity, balance DD and relative DD%, equity DD and relative DD%, used/free margin, margin level, deposit load %, risk-closed and first-ruin flags. Initial time null, timestamps optional nondecreasing integer seconds, repeated within candle; sequence is observed-event order, not tick precision. Balance-only rows have null equity/margin fields; chart clients should filter unavailable values per series (not replace with zero).

Streaming stride doubling retains up to 900 regular points, first 64 risk-event observations, and fixed pins for initial/final, every scalar balance/equity and margin extremum, first stop-out and first ruin. Union deduplicated by sequence, chronological, at most 980 points (<=1000 contract). Ties retain earliest extremum; exact statistics independent of sampling. `observations`, `returned`, `truncated`, `stride`, `risk_events`, `risk_events_omitted` and `pinned` identify reduction and retained evidence; other local extrema and risk observations may be omitted. No full history retained. No VPS dashboard; structured curves can be rendered client-side. Strict finite JSON validated. Whole-job 1 MiB serialized size and overhead measured in R5, not claimed from this fixture alone.

## Acceptance

Local pinned-base Python 3.12: 4 new focused account tests plus 11 existing execution/summary/recorder tests = 15/15 PASS; existing margin suite 9/9 PASS. Hand-calculated separate nominal/relative maxima, empty/disabled margin, zero/negative equity, pre/post liquidation snapshots, timestamp/risk flags, balance mutation, on/off outcomes with recorder and account combined, 5001-observation bounded curve with pinned extrema and omitted-event count. Synthetic curve report under 1 MiB, not full MCP response. No long-running dataset benchmark or VPS deployment; R5/R6 pending.
