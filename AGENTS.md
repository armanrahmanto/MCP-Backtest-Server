# MCP Backtest Server — agent instructions
Mission: reusable trading research and offline backtests for MQL4/MQL5; AI supplies algorithms, server supplies data and computation.
## Startup
Read this file and docs/CHECKPOINT.md; verify main HEAD. Recall relevant MCP Memory keys prefixed mcp-backtest-server. Read domain docs only as needed. GitHub is canonical; memory is supplementary.
## Rules
- Preserve proven logic; concise code, no speculative infrastructure. Use compact decision logs for material choices.
- Python reference algorithms must have explicit MQL4/5 semantics and independent execution adapters. No universal transpiler.
- Default 500000 candles, maximum 1000000, maximum history 10 years, candle cache 5 GB. Reject explicit excess; protect active datasets. Tick and artifact limits pending.
- Offline only; no live orders or trading credentials. Isolate submitted code and bound resources; do not disrupt other VPS services.
- Separate functional correctness from profitability; avoid lookahead/repaint. Record dataset, parameters, algorithm version, assumptions and failures. Manual MetaTrader validation; no automatic compiler CI.
- Save reusable algorithms and research summaries in KebondalemKTA/Forex-EA-Lab when authorized; never publish private data or bulk market data.
- Direct commits to main in this repository permitted. No unrelated repository or VPS changes. Test critical behavior proportionally.
- Update checkpoint at milestones and material decisions; record durable knowledge in MCP Memory. If memory unavailable, continue from GitHub checkpoint.
## Routing
Architecture: docs/ARCHITECTURE.md; roadmap: docs/ROADMAP.md; audit: docs/REPOSITORY_AUDIT.md; MQL and research protocols: corresponding docs.
