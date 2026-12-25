# VPS baseline — 2026-12-25
Ubuntu 26.04 x86_64, 1 vCPU Skylake, 1.6 GiB RAM, 1.0 GiB available at audit, 5.3 GiB swap, 23 GB available disk. Existing MCP and runner services remain active.
Manual SSH preparation: mcpbacktest service user; /opt/mcp-backtest and /var/lib/mcp-backtest/{cache,results,tmp}. Isolated uv 0.14.0, Python 3.13.18, NumPy 2.5.5, Pandas 3.1.2, PyArrow 27.0.0, SQLite 3.55.0; imports passed as service user. App 416 MB. System Python unchanged.
| Candles | Generate s | Six SMA s | Write s | Read s | Parquet MB | Peak RSS MiB |
|---:|---:|---:|---:|---:|---:|---:|
|500000|2.880|0.050|0.313|0.094|16.69|251.8|
|1000000|0.171|0.186|0.627|0.242|32.18|324.0|
Synthetic data, round-trip equality PASS both sizes; cumulative process peak RSS, cold-start effects possible. Not execution-engine benchmark. Keep one worker; proposed systemd memory high 512 MiB/max 768 MiB, CPU quota 80%, nice 10, not yet enforced. Defer Numba until measured need. MCP SSH workspace not approved; manual SSH used. Next M1 data engine; verify real data source and cache enforcement. Execution engine selection remains pending.
