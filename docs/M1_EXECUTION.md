# R5.1 — M1 multi-timeframe execution

Status: source acceptance PASS; deployment pending. User decision: M1 OHLC is the standard execution resolution for Forex research. Do not introduce a real-tick engine, extra tick storage or VPS services. Keep existing direct Broker.bar callers and R1–R5 reporting intact.

## Example

```python
import numpy as np
from mcp_backtest.execution import Broker, MarginSpec
from mcp_backtest.execution.multitimeframe import prepare_m1, execute_m1
from mcp_backtest.reporting import reporting_result

def research(data, params):
    plan = prepare_m1(data, params.get("timeframe_minutes", 15))
    close = plan.candles["close"]
    # Illustrative causal signal, not a recommended trading strategy.
    signals = np.zeros(len(close), dtype=np.int8)
    signals[1:] = np.sign(np.diff(close))
    b = Broker(10000, 0.2, 0.01, 1, margin_spec=MarginSpec(100,100),
               record_trades=True, record_account=True)

    def signal(broker, side, i, closed_at, execution_at):
        for ticket in list(broker.positions):
            broker.close(ticket)
        broker.send(side, "market", 0.01, signal="example")

    meta = execute_m1(b, plan, signals, signal)
    # Optional explicit end-of-test closure, not performed by adapter:
    # for ticket in list(b.positions): b.close(ticket)
    return reporting_result(b, extra={"execution": meta})
```

## Data and signal semantics

- Supply canonical cached BID **M1** OHLCV, timestamps int64 UTC epoch seconds aligned to minute opens; max 1,000,000 source candles. The helper validates timestamps, shapes, finite positive OHLC and nonnegative volume, but cannot prove source timeframe or price side from arrays alone; caller selects the M1 BID dataset key. No fetching, downloading or synthetic gap fills.
- Supported strategy timeframes 1,5,15,30,60,240,1440 minutes, fixed UTC buckets (H4/D1 boundaries may differ from a particular native broker server timezone). OHLC = first open, maximum high, minimum low, last close; volume summed. M1 reuses input views. Higher timeframe candles derive from the same minute dataset, not a separate higher-timeframe feed.
- Only nonempty, confirmed buckets returned. Exclude the leading bucket if the source starts partway through it (unknown prehistory); exclude terminal bucket if last available minute does not reach nominal close and no later bucket confirms it. Interior partially observed buckets are retained with available-minute counts and complete flags; empty buckets not fabricated. Source gaps counted as intervals >60 seconds, including market closures; cannot distinguish missing quotes from closed market. Caller can choose whether to exclude incomplete buckets/signals; UTC closure and next available quote, not broker-native parity.
- `plan.candles` provides chronological strategy OHLCV; `plan.close_time` nominal close boundary, `plan.execution_index` first available next-bucket M1 index or source-length sentinel, `plan.minute_count` and `plan.complete` quality flags. Compute signals from closed candle data causally, not from execution mapping, future gaps or future candles. Precomputed arrays allowed for CPU efficiency; caller must independently prove prefix invariance. No signal uses current execution minute high/low/close. Do not mutate input data or plan arrays while running.
- Pass aligned -1/0/+1 signals and callback `on_signal(broker, direction, strategy_index, closed_at, execution_at)`. Nonzero only; next available minute open, including across gap; terminal signals with no entry quote censored, never filled at the previous close. Counts distinguish dispatched (not necessarily filled), gap-delayed and censored. Signals copied before execution. Strategy callback decides actual direction/lots/order type/exits, may use existing Broker.send/close/cancel. Optional `on_minute_open(broker, minute_index, execution_at)` allows causal minute-open management before the signal callback. No automatic native trailing-stop implementation.

## Execution and reporting

- Every available M1 OHLC goes through unchanged Broker.bar, including periods of exposure without signals. When a callback is due, first pass the opening quote as flat OHLC to the same Broker.bar with the same timestamp. This resolves prior gaps, pending fills, SL/TP and risk before new decisions. Then process the genuine M1 OHLC once; opening quote re-observed at same timestamp, not a synthetic strategy candle or extra minute. Optional minute management therefore increases mark observations. No rule or arithmetic changes inside Broker, no new private fill implementation. Legacy mark model includes this actual minute opening observation where a callback occurs; existing report model names unchanged, execution metadata identifies M1 adapter.
- Pending, SL/TP, hedging, costs, margin rejection, liquidation and ruin follow existing selected legacy or margin OHLC mode. No forced close at test end. Reporting modules and strict result budget reused; pass returned metadata as extra. MAE/MFE/equity based on existing observations including opening quote at callbacks. Fixed spread remains, no known tick order inside one M1, no native broker gap/slippage/latency parity or guaranteed worst case.
- Vectorized aggregation once, O(source candles) storage/time plus one chronological execution pass; only callback minutes have an extra flat opening observation. No raw tick history or skipping active risk observations, no automatic optimization or new long-running benchmark. Data cache, 1-worker/timeout and job API unchanged.

## Acceptance

Pinned base fa0f63b86d4e0189ea1a4b0a9d6e1c7110a22511 source/test Git object hashes matched. Local six focused adapter tests + two existing integration fixtures = 8/8 PASS (0.198s). Cover UTC M5 aggregation and partial/gap counts, prefix stability and next-available/censored signals, next-open entry and same-minute TP in legacy/margin reporting, pending and ruin before callback, optional minute-open context, no-signal equality to direct M1 Broker with open exposure in both modes, invalid inputs and empty strategy window. Initial fixture expected one gap but input had two; expectation corrected, no source behavior changed for that failure. Broker and reporting implementation untouched. Prior R5 full regression 43/43 plus 9/9 margin and dynamic controlled evidence retained; no repeat. No production changes, installed MCP acceptance R6 pending.
