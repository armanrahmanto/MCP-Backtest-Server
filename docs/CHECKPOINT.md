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
