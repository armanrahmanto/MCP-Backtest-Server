# Reporting and signal analysis roadmap (R0–R6)

Status: PLANNED, documentation only, 2026-12-26. This is an additive roadmap, not a replacement for historical M0–M7 or Account & Margin acceptance. No implementation or deployment is authorized by this document alone.

## Baseline and objectives

- Repository baseline: 918a6ba5e9f7410cd1fc74e8146af42934bf417e. Last documented Account & Margin production acceptance: bf486af, external job 4d8cee5e870147f3b94affde9aa1990a, 9/9 PASS. R0 must verify the actual deployed version before future implementation; Git HEAD is not deployment evidence.
- Existing Broker.summary(), Broker.closed (ticket, entry, exit, net P/L), optional margin simulator, legacy OHLC mode, compatibility functions, bounded optimizer, worker and MCP job/result contract are retained.
- Recent read-only audit found strategy-specific monthly metrics, relative DD, MAE/MFE and multi-horizon signal studies in persisted QTrend/KVO jobs. Standardize reusable calculation, not strategy logic. Reference jobs: execution 830c3265e55246eaa91048d955a731c8; signal quality bc67f443ebe846f883fadedd01e73f24; ablation 264d5f8704144035a86d0f5971b29a94.
- Goal: MT4/5-style research reporting, not native terminal parity. Python reference semantics remain compatible with MQL4/5 where explicitly defined; offline only.
- Proposed modules: execution/recorder.py (trade records, excursions), reporting/statistics.py, reporting/curves.py, research/signal_analysis.py. A reporting package initializer is fine. Integrate minimally; no new engine, service, database, or MCP endpoint unless an evidenced need is separately approved.

## R0 — Baseline and result contract

- Pin source, dataset identity/window, strategy source hash, parameters, costs and execution model. Record existing regression and representative production evidence; confirm deployment SHA separately.
- Specify opt-in reporting configuration and versioned additive result schema; keep default legacy output and public API compatible (including Broker.closed and Broker.summary()). Missing/unavailable metrics are null or explicitly unavailable, never fabricated zero; strict finite JSON.
- Specify timestamp convention (UTC epoch seconds, candle granularity, event order within modeled candle), deposit currency/points, realized vs floating P/L, spread/commission conventions, end-of-test open positions and no silent forced closure.
- Establish timing/memory/output-size baseline under identical workload.

Acceptance: frozen fixtures and golden output recorded; default engine behavior and schema compatibility tested before feature integration; scope and definitions documented. No claims of native MT parity.

## R1 — Standard Statistics

Derive from closed transactions in one pass where practical, no candle replay. Keep existing statistics unchanged. Add realized ROI (net closed P/L / initial balance), largest and mean profitable/losing trade, average win/loss magnitude ratio, max and mean consecutive wins/losses, largest cumulative profitable/losing streaks, median trade P/L and standard deviation (optional). Clearly distinguish longest streak by count from greatest cumulative streak by amount, define breakeven as breaking a streak, loss magnitude vs signed values, denominator and empty-sample conventions. Preserve existing profit factor null convention when no losses. If open positions exist, distinguish realized ROI from equity return.

Acceptance: hand-calculated fixtures for mixed P/L, wins only, losses only, zero trades, breakeven, and differing longest vs largest monetary streaks; no NaN/Infinity; reconcile gross profit, gross loss, net P/L, counts with legacy summary. No new candle pass.

## R2 — Trade Recorder + MAE/MFE

Optional observer/recorder, never determines fills, exit or risk. Preserve Broker.closed tuple ordering and API (add optional context without requiring existing callers to change).
- Record ticket, side, order type, lots, submission/fill/exit candle time, entry/exit price, applicable SL/TP, gross P/L, entry/exit commission and net P/L, holding duration, exit reason (manual/SL/TP/stop_out/account_ruin, strategy-provided signal label where available). Missing timestamp/strategy context in legacy callers stays null, no invented values.
- Record rejection/cancellation separately from closed trades where relevant. Count and distinguish event-level and ticket-level stop-out semantics using existing engine counter.
- Track MAE/MFE only while position is open; reuse executed/observed bid/ask quotes, including entry and exit event, never price extremes before entry or after exit. Signed MAE <= 0, MFE >= 0 relative to entry; specify excursion baseline and inclusion/exclusion of commission (gross mark-to-market vs net realized comparisons must be consistent). Record points and deposit currency, optional ATR-normalized values using ATR known at entry, time-to-extreme at candle precision, exit efficiency where MFE > 0, potential-profit giveback using same cost basis. Undefined ratios are null.
- Legacy close-marked OHLC observations and optional adverse-first path have different granularity; label the model. If legacy cannot infer intrabar excursion, return sampled-only or unavailable rather than changing fill policy.
- Aggregate buy/sell counts, wins/losses, profit, holding-time summaries, exit-reason counts and entry/exit hour/day/month distributions; UTC default, document attribution (entry cohort vs realized exit period) and denominator.

Acceptance: reconcile records and commissions with closed-trade tuples and ending balance, preserve pending/market/hedging/SL/TP/gap/stop-out outcomes for recorder on/off, verify long/short excursions using hand-computed price paths, no pre-entry/post-exit leakage including same-candle entry/exit, ties and missing timestamp handling. No fabricated tick timestamps. Preserve legacy results.

## R3 — Account Statistics & Curve

Reuse current account snapshots and existing observed risk levels; do not modify margin, stop-out, liquidation or ruin behavior.
- Initial/final balance/equity, peaks/minima, absolute drawdown below initial capital, max nominal and max relative peak-to-trough drawdown for balance and equity separately. Relative drawdown = (running peak - current) / running peak at that moment for positive peak; track maximum separately from nominal maximum. Explicit zero/negative-equity handling. Recovery factor = realized net profit / maximum equity drawdown (null if denominator zero); label definition, do not claim native parity.
- Max used margin, min free margin, min margin level with used margin > 0, max deposit load = used margin/equity for positive equity, existing rejected orders and stop-out counts, first observed stop-out/ruin candle timestamps, explicit margin-disabled nulls.
- Time series: balance/equity, drawdown, margin/deposit load; UTC, bounded sampling preserving start/end and key extrema/risk events with explicit truncation metadata. Exact aggregates computed on all observations, never from sampled curve. Do not imply chronological tick precision.
- Proposed default <= 1,000 curve observations per series, <= 100 detail trades in response, full aggregate over all closed trades. Keep strict serialized job output <= 1 MiB including wrapper metadata; verify actual UTF-8 bytes, reserve space for parameters/source/envelope where appropriate, compact or omit optional details deterministically. Never silently truncate aggregates. Full bulk artifacts/pagination deferred unless needed and separately designed.

Acceptance: hand-calculated balance/equity paths including different nominal vs relative maxima, no trades, gaps, negative equity, disabled/zero margin, stop-out/ruin; aggregation independent of curve sampling, preserve extrema or report limitations if event count exceeds cap. Compare recorder/reporting on vs off on same fills, P/L, balance, margin events.

## R4 — Independent Signal Analyzer

Reusable research/signal_analysis.py; independent of Broker, lot sizing and account survival. Input aligned timestamp/OHLCV and immutable causal signal array (direction, signal time, optional price/ATR/context); default signal on closed candle, execution/reference on next available open unless explicitly documented otherwise. Never use future data to decide signal or filter.
- Forward directional returns and accuracy; per-signal excursion over fixed horizons; counts, win rates, distributions, mean/median returns and MAE/MFE; buy/sell splits and signal frequency.
- Configurable horizon grid default 1,2,4,8,16,32,64,128,256 candles (bounded by data and resource limits). Mark incomplete right-edge horizons censored/excluded with valid sample counts per horizon. Overlapping signals allowed, explicitly label dependence; no overstated independent sample inference.
- Target hit rate, first touch SL/TP, time-to-target, fixed spread sensitivity and optional ATR normalization based only on information available at signal time. Use bid/ask consistently; distinguish raw price returns from cost-adjusted returns. If both target levels hit within same candle and order unknown, record ambiguity separately or use explicitly declared deterministic policy; never silently assign a favorable order.
- Filter comparison/ablation using identical data, horizons, execution reference and costs; report sample attrition and baseline vs filtered outcomes. Select parameters on training only; held-out evaluation not used to tune the same candidate. Preserve existing chronological optimizer.
- Use vectorized NumPy where justified; bound horizon count, signal count and temporary memory; avoid allocating candle-by-horizon-by-signal matrices or rescanning all data for each signal. No new data fetch or replay required for routine analysis.

Acceptance: synthetic bullish/bearish/flat and ambiguous first-touch fixtures, known returns and MAE/MFE, exact horizon alignment and tail censoring, spread and ATR basis, filtered-sample reconciliation and split isolation. Prefix invariance: signals through time t unchanged when future candles change or are removed (test strategy separately from forward-label calculation). Signal analysis never changes execution outcomes.

## R5 — Integration and regression

- Run existing focused engine and account margin regression (documented 9/9 baseline), golden fixtures for R1–R4, JSON size/finite values and backward compatibility; use actual Git SHA and record job IDs, parameters, dataset and caveats. Reuse prior evidence for unchanged components where appropriate.
- Benchmark identical strategy/dataset/params with reporting off vs on, preferably cached XAUUSD M1 354401 candles. Compare same margin mode and same trade/event count, repeated controlled runs, wall time and peak memory; no comparison of unlike workloads. Proposed performance targets: <= 5% overhead reporting off, <= 15% full standard reporting on vs corresponding baseline; treat noise and workload sensitivity explicitly, investigate misses and document any approved trade-off. Signal analysis measured separately against representative signal/horizon workload. Preserve worker timeout, memory, one-worker, 500k default/1m max candles, 10-year history, 5 GB cache, 1 MiB output limits.
- Functional correctness and profitability remain separate. No native MT4/5 parity claim without manual terminal validation.

Acceptance: no unexplained changes to legacy transaction behavior, zero failed required checks, bounded output/resources, transparent measured performance and documented limitations. Do not force a performance claim if not measured.

## R6 — Deployment and acceptance (future, separately authorized)

- Update README and relevant user examples, CHANGELOG and CHECKPOINT with actual evidence; reconcile stale margin capability text.
- After separate implementation/deployment authorization, use established VPS procedures, verify exact deployed SHA/imports/API/worker/dedicated backtest tunnel, run focused external MCP acceptance on installed code, confirm result retrieval and rollback/recovery path. Preserve unrelated services; no live trading.
- No new MCP endpoint unless needed; use existing research_run/result_get. Graphs rendered in ChatGPT from structured results; no VPS web dashboard or visual replay.

Acceptance: production smoke and regression evidence for installed modules, verified results and version, documented residual limitations. No deployment or tests conducted for this planning-only commit.

## Scope limits and decisions

- OHLC Bid + fixed spread is not tick history. Adverse-first is one deterministic path, not guaranteed worst-case. Legacy close-marked mode has limited observations. Same-bar chronology, gap fills and exact native broker behavior cannot be inferred; expose model and ambiguity.
- Preserve existing single-symbol hedging, margin modes and costs. Swap, dynamic spread, tick replay, multi-symbol margin, MT5 netting, genetic optimization, Monte Carlo, walk-forward and dashboard deferred.
- R0–R6 is incremental and checkpointed; avoid reworking validated components. Proposed active-work estimate 4–6 hours, not a guarantee; no implementation started.
- Compact decisions: stats post-process closed trades; recorder reuses observed quotes; account metrics stream exact aggregates plus bounded curves; signals independent with causal reference; rendering client-side. These are design targets subject to R0 validation.
