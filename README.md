# MCP Backtest Server

Offline AI-driven trading research on VPS, with Python reference algorithms designed for MQL4/MQL5 portability. M1–M6 accepted in production; v1.0.0 source finalized, release tag pending.

## Workflow
1. Inspect `server_status` and `data_catalog`.
2. If needed, queue `data_fetch` with symbol, timeframe, inclusive ISO dates and side.
3. Submit `research_run` with cached dataset key, Python source defining research(data, params), parameters, algorithm, category and version.
4. Poll `job_status`; use `job_cancel` when needed.
5. Retrieve full persistent source, parameters and results via `result_get`; find prior jobs with `research_list`.
6. Export reusable research to Forex-EA-Lab following its repository rules.

## Capabilities and limits
- Dukascopy candle cache; default 500,000 candles, maximum 1,000,000, history up to 10 years, subject to availability.
- One bounded worker; offline sandbox; no live trading.
- MQL-style numerical reference functions and independent candle broker with hedging, pending orders, SL/TP and fixed spread.
- Persistent job metadata and source hashes; legacy metadata may be absent.
- Grid optimization up to 32 combinations, chronological holdout default 70/30.
- No tick replay, margin, swap, stop-out, native MT parity, indicator warm-up or walk-forward. Drawdown is sampled equity. Candle ambiguity is modeled, not resolved by actual ticks.
- Research results are not proof of profitability; source must avoid lookahead and repaint.

See [examples](examples), [research library](docs/RESEARCH_LIBRARY.md), [operations](docs/OPERATIONS.md), [architecture](docs/ARCHITECTURE.md), [checkpoint](docs/CHECKPOINT.md).
