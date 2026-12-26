# Checkpoint
M0 — design foundation. Nine-repository initial selection complete; no runtime benchmark or deployment.
Agreed: Python MQL4/5-compatible reference; VPS compute; 500k default/1m max candles, 10 years max, 5 GB candle cache; permanent reusable research in Forex-EA-Lab; MCP Memory for development; direct main commits permitted.
Next: verify foundation files, record memory, read-only VPS audit, resolve dependency/license compatibility, then M1. Engine choice pending benchmark. Tick/artifact quotas and submitted-code isolation pending.

VPS audit and isolated Python environment completed manually. Synthetic 500k/1m candle benchmark PASS; see VPS_BASELINE.md. Next M1 data engine implementation and real-data validation. MCP SSH workspace approval pending; no backtest service deployed. Dependency/license checks remain component-specific.

M1 initial validation/cache/Dukascopy adapter implemented. VPS real XAUUSD M1 smoke test PASS (6840 candles); see M1_VALIDATION.md. Next cache eviction/lease/recovery tests and larger dataset validation; incremental fetching and staging bounds pending. M2 follows M1 critical acceptance.

M1 large real-data test PASS at 8936296: 354401 XAUUSD M1 candles, 92.581 s initial, 0.201 s cache hit, 285.5 MiB RSS; two unit tests PASS. Next overlapping-range reuse and staging quota/recovery; no MCP service deployed yet.

Incremental real-data validation PASS at 5b47ab7 (user SSH output): XAUUSD M1 BID 2026-11-01 to 2026-12-18, 48015 candles, 35595 reused, 12420 new, only Dec 1–13 downloaded, 3.971 s, 34 gaps, zero irregular intervals. Overlapping requests reuse data; merged datasets still duplicate storage. Next staging quota and crash reconciliation before M2.

M1 acceptance: PASS at 422ce65, user VPS output 2026-12-25. Both unit tests PASS (2.599 s), simulated missing/damaged/orphan/staging file recovery PASS. TMPDIR must be /var/lib/mcp-backtest/tmp because /tmp tmpfs is smaller than disk reserve. M1 closed for MVP; staging checks are soft, abrupt crash and same-size corruption not verified, tick data deferred. Next M2 Python–MQL compatibility. No MCP service deployed.

M2 MVP accepted at 2732423: user VPS test_compat.py 3/3 PASS in 0.075s. Reference series, MA, oscillators, volatility, extrema, trading arithmetic and candle state implemented. Native MetaTrader numerical parity remains unverified; tick PnL assumes constant tick value. Next M3 persistent jobs and isolated research execution; no service deployed yet.

M3 intermediate PASS at 913845d: Bubblewrap 0.11.1 works as mcpbacktest despite direct unshare failure; Python sandbox filesystem/network/read-only checks PASS. Job lifecycle test PASS 0.056s; integrated OsMA research on 354401 XAUUSD M1 BID candles completed in 4.317s, 354368 valid, min -20.89225076033027, max 19.51701157318924. No dynamic code enabled yet. Next enforce resource limits and dynamic execution contract before MCP exposure. Test job database temporary; no permanent research artifact yet.

M3 worker deployment PASS at f97a6b0: enabled/active mcp-backtest-worker.service, cgroup v2 CPUQuota 80%, MemoryHigh 512MiB, MemoryMax 768MiB, swap 128MiB, TasksMax 64, nice 10; idle MemoryCurrent 61902848 bytes, persistent jobs.sqlite mode 0600. Resource enforcement under load not yet tested. Existing unrelated systemd warnings left untouched. Next bounded dynamic Python contract and MCP interface.

M3 dynamic research PASS at b048de0: persistent job 003cc3aa1ccf4b50bde33e1187d52409 completed on actual VPS service. 354401 candles, 354368 valid, 175552 positive, 178816 negative, zero 0; execution 5.031s, cgroup peak 420036608 bytes, current 293601280 bytes. Source/params/result persisted. Next MCP interface and bounded adversarial/cancellation tests before endpoint exposure. No public endpoint yet.

M3 local MCP E2E PASS at 5ad5545: SDK 1.30.0, API enabled/active on 127.0.0.1:8767, peak 48693248 bytes, zero restarts. Seven tools discovered, six called successfully. Job 658a6600e94c4ea9a52ef6d21861af00 completed with 354401 candles; queue 0.258s, execution 6.116s. Completed-job cancellation no-op verified. Active cancellation, output abuse, data_fetch via MCP and authenticated external transport remain unverified.

M3 targeted safety tests PASS on deployed 5ad5545 code: active cancellation a03a94fa871648219c7ca4a1969da52e with observed child process and cleanup; oversized output job 47962328dab149e1b2e7a3553ce2f33a failed as expected; subsequent job 3856044f096a4b1889b83d7181e76e35 completed. Both services active. Minor diagnostic issue: oversized output error contains truncated output rather than explicit limit message. Not comprehensive security audit. Next authenticated tunnel, verify existing tunnel topology without changing other services; data_fetch MCP invocation pending.

M3 functional acceptance PASS 2026-12-26: independent OpenAI secure tunnel installed by user, existing runtime 0.0.23, seven connector tools discovered in ChatGPT; server_status, data_catalog, research_run and result_get succeeded externally. Dynamic OsMA job 9be2cf4f727d40a79e684ac7001d71c4 completed, 354401 candles, 354368 valid, 175552 positive, 178816 negative, min -20.89225076033027, max 19.51701157318924; queue 0.303s, execution 6.100s, identical to prior local result. No need to repeat M0–M3 acceptance. Next M4 offline execution engine, benchmark/select candle adapter, explicit intrabar assumptions, pending orders, SL/TP, hedging, costs and drawdown; tick support staged. External data_fetch, native MT parity, full security audit and hard resource abuse tests remain pending. Known worker stdin timeout gap and output diagnostic issue to address proportionally. No live trading. Keep existing services unchanged.

## M4 progress — 2026-12-26 (not accepted)
- Prototype offline single-symbol candle broker committed f47a951bc28c12027ab0af0487c82f985f2a8fbb in src/mcp_backtest/execution/__init__.py. Smoke test on VPS passed hedge, spread, pending stop/limit and conservative SL.
- VPS Python 3.14.4: Backtesting.py 0.6.6, 500000 bars, 4999 trades, 10.898s, peak RSS 241304 KiB. NautilusTrader 1.231.0, 500000 bars timed out at 120s; 50000 EUR/USD bars, 999 orders, 17.812s, 366852 KiB. Internal prototype 500000 streaming bars, 5000 closed trades, 8.918s, 15640 KiB. Workloads/statistics differ; not a controlled apples-to-apples comparison.
- Prefer independent candle broker provisionally; Backtesting.py reference, NautilusTrader tick candidate deferred. Backtesting.py hedge passed; pending entry candle touching SL and TP deferred exit to following candle.
- Existing dynamic research runner can import execution module after deployment; production unchanged. Next: fix gap/open priority and intrabar ambiguity, validate all order types and costs, persist tests and example research, verify Git sync and sandbox integration. Margin, swap, stop-out, tick execution and native MT parity remain unimplemented. Drawdown currently close-marked only. Do not mark M4 accepted yet.

### M4 follow-up
- 807c6b4 fixes opening quote priority; 6bbcb0c persists five passing regression tests (four pending types, hedge costs, opening gap, ambiguous entry, cancellation). Tests executed on VPS against exact candidate source loaded in memory, not a fresh checkout.
- f2adeb6 adds examples/periodic_execution.py. VPS contract smoke: 1000 constant bars, 10 trades, balance/equity 990 from 1000, drawdown 10, spread 1, process 217 ms. JSON serialization passed.
- Candle prototype and research contract implemented. Acceptance remains conditional: fresh workspace sync, actual Bubblewrap job with adapter, broker lot/tick constraints, and deployment verification pending. No production service changes. Native tick, margin, swap, stop-out and intrabar equity drawdown unsupported. Next verify isolated sandbox, then decide deployment separately.

### M4 checkout validation
- de23ed7 and 179720a add optional lot constraints and explicit pending/SL/TP tick alignment. Six regression tests passed on actual synced VPS checkout 179720a (0.005s).
- MCP SSH sync succeeded; transient STALE_REVISION resolved on retry. Nested Bubblewrap probe failed with namespace permission denied inside SSH execution environment; this does not establish a failure of the existing production worker sandbox.
- M4 CONDITIONAL PASS, source complete for limited candle prototype. Remaining acceptance: isolated worker sandbox run with current adapter and example; no production changes authorized for this test. Do not repeat benchmarks or passed tests unless code changes.

### M4 worker acceptance
- External MCP restored. Import probe job 5dfe4c9306be428dba581a68cfb64df0 failed as expected because production has not deployed execution package.
- Actual sandbox job 86623138135a4f54b121854c2dc30007 completed using exact adapter source from 179720a concatenated with periodic example (package import removed). XAU-USD M1 BID 2026-12-14–18, 6840 candles, 69 trades, initial 10000, final balance/equity 9884.37, nominal marked drawdown 138.387, spread 0.2, tick size 0.01, tick value 1, lots 0.01, execution 4.881s. Persistent result retrieved successfully.
- M4 limited candle prototype acceptance PASS for dynamic research path; package deployment and import verification pending. No production modifications. Tick replay, margin, swap, stop-out, native MT parity and intrabar drawdown remain unsupported. Next M5 durable research library; deployment separately.

### M5 progress
History query and MCP tool b6da271; optional metadata and source hash 2f3dab6; standard closed-trade summary and tests e8b05bb. Focused VPS candidate tests passed. Forex-EA-Lab access and AGENTS/learning protocol verified; exchange contract documented. Actual cross-repository export/reuse and deployed MCP history acceptance pending. No production changes.

- Forex-EA-Lab experiment branch exp/mcp-backtest-pilot, commit b073948, stores exact source and original job evidence. Replayed source from GitHub as job 40b31400d30047ec82c65842a09acf12; result equality true, source equality true. Legacy source hash null in export. Main untouched; deployed history and new summary acceptance pending.

### M4/M5 production acceptance
15/15 regression tests passed with isolated disk reserve test 6a3907e. Deployment initially failed due to root umask 077; source permissions restored with 022 checkout and readable files. Tunnel restarted. Named algorithm dispatch fixed in c4c9e36. External job dfb0e57e0ec24bf883893947b8710153 completed using installed Broker module, result {"schema_version":1,"initial_balance":10000,"balance":9884.370000000014,"equity":9884.370000000014,"trades":69,"wins":29,"losses":40,"breakeven":0,"gross_profit":144.82000000000608,"gross_loss":260.449999999993,"net_profit":-115.62999999998692,"profit_factor":0.5560376271837587,"win_rate":42.028985507246375,"expected_payoff":-1.6757971014490858,"drawdown":138.38699999999153,"open_positions":0,"pending_orders":0,"drawdown_model":"marked_equity_not_intrabar","candles":6840,"price_model":"bid_ohlc_fixed_spread","execution":"close_market_conservative_intrabar"}. Eight MCP tools available; metadata filters and hash verified. M4/M5 PASS for limited candle scope. Next M6 optimization/OOS. Native tick, margin, swap, stop-out, native MT parity remain unsupported.

### M6.1
Bounded grid optimizer 82f088d, max 32 combinations, chronological 70/30 default, finite score, training-only ranking, cold-start holdout. Actual production dynamic source pilot 959682ddf33f4d8ca4dcf3a4b0545118 completed in 5.418s on 6840 XAUUSD M1 candles. Four periods 50/100/200/400; best 50, training net -28.344 (4788 candles), OOS -34.769 (2052 candles). Functional pilot PASS, not profitable. Module deployment and focused tests pending; no production changes. Next test split isolation, bounds and metric handling; provide reusable example and deploy. No warmup or walk-forward yet.

### M6.2
Three focused optimizer tests PASS in production dynamic sandbox job ebbbf2af4a8b4aa5ab8f05d6e2a023b6 (holdout isolation, limits/nonfinite metric, minimization). Tests committed 0242f3b; reusable example b2cffcc. Pending deployment and permanent module import acceptance. No service changes.

### M6 production acceptance
Deployed 6624261, import PASS. External permanent module job ea61055102f54ba8b0fcbef2bb8f29cf completed; best period 50, train net -28.343999999986863, OOS net -34.768999999993866, execution 5.314187526702881s. M6 PASS for bounded chronological cold-start holdout. Next M7 release/recovery. No warmup or walk-forward.


## Account & Margin Simulator — 2026-12-26
M1–M6 implemented; candidate c494db4 passed nine focused dynamic VPS tests (job 6b585928fe504e60a5ad89a438cf76b3). Regression source in tests/test_account_margin.py; assumptions and benchmark in docs/ACCOUNT_MARGIN.md. M7 documentation complete; production deployment and installed-module smoke test pending. Legacy default preserved. No live trading. Resume with deployment using established VPS procedure; do not repeat dynamic tests unnecessarily.


### Account margin production acceptance — PASS
Deployed bf486af via root VPS procedure; import PASS, API and worker active. Tunnel stopped during service restart and was started separately; connector refresh succeeded. Workspace permanent regression 9/9 PASS via python3 (247 ms). External production sandbox job 4d8cee5e870147f3b94affde9aa1990a imported installed module and returned all nine cases PASS. Milestone closed for optional single-symbol OHLC scope; native MT parity and tick replay remain unverified. Future deployment must check dedicated backtest tunnel after service restart.

## Reporting and signal analysis — planned 2026-12-26
Read-only audit and additive R0–R6 roadmap recorded in [REPORTING_SIGNAL_ROADMAP.md](REPORTING_SIGNAL_ROADMAP.md). Scope: Standard Statistics, optional Trade Recorder + MAE/MFE, Account Statistics & Curve, independent Signal Analyzer. Retain historical milestones, engine, simulator, optimizer and existing MCP contract. Next (when implementation authorized): R0 baseline/result contract. This checkpoint is documentation only; no source, test, deployment or VPS changes, and no new acceptance claimed.

### R0 — Flexible research timeout prerequisite
Baseline actual job fb0f2541f1554f1089f63a660df4ef1c PASS (legacy summary/closed tuple; Broker class SHA256 935de7ebaf1f1c5d161d883892eb79df196ec5599550d27dbe22ba726d568744). Combined benchmark f9b116eeae454065903070a0090b7244 timed out at 120s; legacy-only job 121654e331e148b1b61f62f696021b07 completed: 354401 XAUUSD M1 BID candles, 6.82084s loop, 3545 trades, net 120.614, peak RSS 176284 KiB. Margin timing not yet measured; do not infer it from timeout. Timeout candidate adds optional 10–1800s integer, default 120s, API/worker validation, bounded stdin handling and focused tests. Local Python 3.12 regression 23/23 plus account margin 9/9 PASS; MCP schema inspected locally. No trading-engine changes. Production deployment/connector refresh and separate margin benchmark pending; R0 remains open.

### Flexible timeout production acceptance — deployment and API PASS
User terminal evidence: deployed 56ad5ab05e8b98612216f19729cc17c177e948b3, queue empty before checkout, 23/23 tests PASS (0.460s), API/worker/tunnel active. Connector refreshed; external server_status confirmed default/min/max 120/10/1800 seconds, one worker and live trading false. External margin benchmark e1b1899b56ed4958a387b53bb7cfd26c submitted with timeout_seconds=600, confirmed in API response; actual long-running timeout enforcement/result not yet verified. Same 354401-candle dataset/workload and margin mode as failed combined benchmark; no engine changes. Next retrieve benchmark result, record timing/fingerprint, complete R0 result contract. R0 open.

### R0 acceptance — PASS (2026-12-26)
External margin benchmark e1b1899b56ed4958a387b53bb7cfd26c completed with requested 600s; 125.18315s loop, 130.63429s job, 175640 KiB peak RSS, 3545 trades, net 120.614, sampled equity DD 1345.922. Broker fingerprint matches golden. Legacy 6.82084s, same aggregate trades/P&L, DD 1340.672; ~18.35x margin loop cost for this workload (single runs, not general performance guarantee). Flexible timeout proven beyond 120s. Frozen fixtures, evidence IDs, result contract and resource/compatibility guardrails: [REPORTING_BASELINE_CONTRACT.md](REPORTING_BASELINE_CONTRACT.md). R0 closed for OHLC baseline scope; no native MT parity claimed. Next R1 pure closed-trade statistics. No production changes in this documentation commit.


### R1 — Standard Statistics (source acceptance PASS, 2026-12-26)
Additive opt-in `mcp_backtest.reporting.standard_statistics(closed, initial_balance)`: one pass over legacy closed trades, constant auxiliary storage, no candle pass, no Broker/worker/API changes. Realized ROI, largest and average trade by sign, win/loss ratio, streak counts/means and cumulative extremes; legacy totals reproduced. Optional median/std deferred. Focused local Python 3.12 tests 5 new + 1 legacy summary regression = 6/6 PASS; pinned base source/test Git object hashes matched. No full regression/benchmark repeated; R5 integration and R6 deployment pending. Usage and semantics: [REPORTING_STATISTICS.md](REPORTING_STATISTICS.md). Next R2 optional Trade Recorder + MAE/MFE. No production changes.


### R2 — Trade Recorder + MAE/MFE (source acceptance PASS, 2026-12-26)
Optional `Broker(..., record_trades=True)` and `bar(..., timestamp=...)` / `send(..., signal=..., atr=...)` context. Recorder observes entry/exit and existing mark quotes; no fill/risk decision changes or candle replay. Closed detail, commissions, duration, reasons, rejection/cancel, signed gross MAE/MFE (ticks and currency), market ATR normalization, efficiency/giveback, exact side/time/holding/excursion aggregates; bounded first 100 trade details and 100 separate order events. Missing times/ATR stay null; legacy close-marked and margin modeled OHLC labeled separately. Existing summary and tuple preserved. Base Git blob hashes matched; focused local tests 11/11 (four new recorder, seven existing execution/summary) plus existing margin 9/9 PASS. No full-suite or benchmark repetition. See [TRADE_RECORDER.md](TRADE_RECORDER.md) for scope and explicit limitations. Next R3 Account Statistics & Curve; R5 performance/R6 deployment pending. No production changes.


### R3 — Account Statistics & Curve (source acceptance PASS, 2026-12-26)
Optional `Broker(..., record_account=True)` observes actual balance mutations, existing legacy equity marks and margin snapshots before/after risk liquidation. Separate exact observed balance/equity nominal, relative and absolute DD, peaks/minima, return/recovery, margin extrema and first risk times. Strict JSON curves: streaming <=900 regular points + <=64 risk events + fixed extrema/start/end/first-risk pins, union <=980 points; explicit truncation and omitted risk count. No new candle pass, price/risk recalculation or decision change. Base source/test Git blob hashes matched; 4 new + 11 existing execution/summary/recorder tests (15/15 PASS), margin 9/9 PASS. 5001-observation synthetic curve preserved extrema and bounds. See [ACCOUNT_REPORTING.md](ACCOUNT_REPORTING.md). No full-suite/benchmark repetition or VPS changes. Next R4 independent Signal Analyzer; R5 full integration/performance and R6 deployment pending.
