# Operations

Production repo /opt/mcp-backtest/repo; Python /opt/mcp-backtest/.venv/bin/python; state /var/lib/mcp-backtest; API 127.0.0.1:8767. Services: mcp-backtest-api.service, mcp-backtest-worker.service, mcp-backtest-tunnel.service.

## Recovery
Inspect systemctl status and journalctl for the three services. If API and worker are healthy but connector refresh fails, inspect the tunnel and start it if inactive, then refresh the connector. Do not restart other MCP services. If imports fail after checkout, check source permissions as mcpbacktest; root umask 077 previously caused unreadable source. Use umask 022 for source checkout, 077 for secret backups.

## Deployment
Verify clean checkout, target SHA and ancestry. Stop tunnel and API to prevent new submissions; ensure no queued/running jobs before stopping worker. Back up jobs.sqlite using SQLite backup API to a private location when changing state/schema. Checkout target with umask 022; verify source readability and imports as mcpbacktest. Start worker/API, verify active, then start tunnel and verify external tool calls. Roll back code to prior SHA if necessary; do not overwrite newer job history. Module-only changes may be loaded by fresh sandbox processes without restart; avoid changing source during active research.

## State
Preserve jobs.sqlite and cache catalog/data; do not commit raw data or credentials. Inspect job status before retrying. Recovery of interrupted jobs is bounded by existing store behavior; abrupt crash, full restore drill and comprehensive security audit have not been accepted. No live trading.

## Research job timeout
`research_run(..., timeout_seconds=120)` accepts an integer from 10 to 1800 (seconds). Omission and old queued payloads use 120; the API stores the selected value and the worker validates it again. server_status reports all three bounds; research job_status reports the effective timeout. The wall-clock budget starts at subprocess launch (not queue wait or cache lease); stdin is a temporary request file so a blocked pipe write cannot bypass the deadline. Polling and process cleanup can add slight overhead. Data-fetch policy is unchanged. Cancellation and single-worker lock are unchanged. The 80% CPU quota, memory, task and output caps remain unchanged; longer jobs occupy the only worker until completion/cancellation/deadline. Refresh the MCP connector after deployment to expose the optional parameter. Do not rerun failed benchmarks without inspecting their cause.
