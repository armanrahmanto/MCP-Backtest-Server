# R5 Reporting integration and regression

Status: functional acceptance PASS; performance accepted with explicit tolerance (legacy target miss retained). No production deployment.

## Integrated opt-in API

```python
from mcp_backtest.execution import Broker
from mcp_backtest.reporting import reporting_result

def research(data, params):
    b = Broker(10000, 0.2, 0.01, 1, record_trades=True, record_account=True)
    t = None
    for i,(ts,o,h,l,c) in enumerate(zip(data["timestamp"],data["open"],data["high"],data["low"],data["close"])):
        b.bar(float(o),float(h),float(l),float(c),timestamp=int(ts))
        if i%100==0:
            if t in b.positions: b.close(t)
            t = b.send(1 if (i//100)%2==0 else -1,"market",0.01)
    if t in b.positions: b.close(t)
    return reporting_result(b)
```

`reporting_result` returns unchanged legacy summary plus versioned reporting.statistics, optional trades, account, curves. Explicit opt-in; independent signal analysis can be included as `extra={"signal_analysis": analysis}` without overwriting legacy fields. Max 750 KiB (including newline, default JSON encoder, strict finite values) against worker result cap 1 MiB and JobStore payload cap 256 KiB. On budget pressure, omit order event details, trade details, then non-pinned curve samples. Truncation and omitted risk metadata updated, exact aggregates/pins never dropped; reject if remaining aggregates/custom extras exceed budget. Existing job API, worker, timeout unchanged. JSON object budget, not a guarantee of transport framing size.

## Functional acceptance

Pinned main base 2c4ca3f46391c0c24f3be3fc22d61e9eb078c75b, all source/test Git blob hashes matched before local changes. Local Python 3.12 unittest discovery: 43/43 PASS (0.489 s), separate account margin 9/9 PASS. Existing local pydantic-settings unresolved-forward-reference warning, no failure. Added R0 golden tuple/summary integration and persistent JobStore near-cap payload test using 110 closed records, 110 cancellations, 128-character Unicode labels, bounded curves and full independent signal summary; strict JSON result <750 KiB and serialized JobStore envelope <1 MiB. Forced small budget preserves statistics, side totals, account totals and curve pins; rejects impossible budget and colliding extras.

## Controlled real-data benchmark

Production dynamic sandbox job 6a37e147a55e43e29600dc6cee244094, source SHA256 539ee121d1d5d5a5a7fd563093f91e376e568dd2edf1288090984aea8f7d0402, completed 37.54299807548523 seconds with 180s budget. Dataset `dukascopy:XAU-USD:m1:BID:2025-12-01:2026-11-30`, 354401 available candles. Installed baseline Broker fingerprint 935de7ebaf1f1c5d161d883892eb79df196ec5599550d27dbe22ba726d568744 matches R0. Candidate modules executed in process-local modules from pinned Git source and exact integration helper, not installed; module hashes and source retained in job. Same strategy as R0: initial 10000, spread .2, tick size .01, tick value 1, commission 0, lot .01 alternating side every 100 bars, explicit final close. MarginSpec(100,100) only in margin mode. Use first 50000 candles legacy, first 10000 margin to avoid redundant long runs; compare only within mode. Two runs per variant in forward/reverse order (baseline/off/on then on/off/baseline). Reporting-on includes UTC timestamps and integrated result assembly; baseline/off have no timestamp conversion. Exact summary and closed-tuple SHA256 equality required across all six runs per mode. Timings include loop + result assembly; raw loop timing retained in job.

| Mode/variant | Total seconds run 1 | Run 2 | Median (2 runs) | Result bytes incl newline |
|---|---:|---:|---:|---:|
| legacy/baseline | 0.899471 | 0.973423 | 0.936447 | 487 |
| legacy/off | 0.933724 | 1.106285 | 1.020005 | 487 |
| legacy/on | 1.627389 | 1.391228 | 1.509309 | 232022 |
| margin/baseline | 3.737622 | 3.789626 | 3.763624 | 701 |
| margin/off | 3.791856 | 3.722421 | 3.757138 | 701 |
| margin/on | 4.298571 | 4.312767 | 4.305669 | 228544 |

| Mode | Trades | Net P/L | Nominal equity DD | Off overhead vs baseline | Full on overhead |
|---|---:|---:|---:|---:|---:|
| legacy | 500 | -232.008000 | 581.440000 | 8.92% | 61.17% |
| margin | 100 | -42.360000 | 180.440000 | -0.17% | 14.40% |

Closed SHA256 legacy 86cd8e8896cdf9898571cd593b64132e467ea776ad3c7ecec262199ded5c66ee; margin 79b3caa72bcd86ca8dd4e4dceca7fe50e56d532ff6d2de20125f29405425e957. Outcome equality passed, including report trade count/net P/L and nominal equity DD reconciliation. No margin rejection, liquidation or ruin in these subsets (covered by local fixtures).

Full dataset independent signal test: 3545 alternating artificial signals, 9 horizons, spread .2, TP/SL 2 quote units, every-other filter; 0.363312 s, 92807 result bytes. Peak process RSS during execution runs 178276 KiB; after signal 183908 KiB. Shared process high-water includes baseline, candidate, data and imports; not incremental per-mode memory. Wall times, not isolated CPU time; scheduling noise and small subsets limit precision. Do not compare unlike mode workloads or compare timing directly to R0 full dataset.

## Performance disposition

Proposed targets off <=5%, full on <=15%. Margin observed off -0.17% and on +14.40%, within targets for this workload, not statistically guaranteed. Legacy off +8.92% (baseline and off runs vary substantially), full on +61.17% (~0.573 s absolute on 50000 candles); do not claim PASS. Local diagnostic cProfile (synthetic 50000 candles, both observers on) identified per-mark curve observation, recorder mark and per-bar timestamp handling as relevant hotspots; not an apples-to-apples VPS measurement. No evidence of changed fill logic, excessive output or repeated candle replay.

R5 functional PASS, performance OPEN. Next: accept legacy optional-reporting overhead explicitly given small absolute time, or narrowly optimize hot path and remeasure matching workload; do not simplify away exact observations or change proven engine arithmetic to meet a percentage. R6 deployment remains gated. No repeat of already-passed full regression unless source changes.


### User acceptance of performance trade-off (2026-12-26)
User explicitly accepts R5 performance tolerance in R5.1 instruction. Retain actual measured legacy off +8.92% and full on +61.17% (~0.573s absolute on 50000 candles), margin off -0.17% and on +14.40%; these are not revised measurements or general performance claims. R5 closed with tolerance, no extra optimization/benchmark authorized. R5.1 M1 execution adapter precedes R6; preserve tested engine and one worker. See [M1_EXECUTION.md](M1_EXECUTION.md).
