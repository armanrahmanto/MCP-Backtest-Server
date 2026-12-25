# Initial repository selection
Preliminary read-only review; no runtime benchmarks.
| Repository | Decision |
|---|---|
| Czarnak/TradeLab | MIT; selective architecture, not full dependency |
| nautechsystems/nautilus_trader | LGPL v3; tick execution candidate, hedging documented |
| tomas-charvat/Dukascopy_downloader | MIT; data adapter; verify data rights and eviction manifest |
| polakowo/vectorbt | Apache 2 + Commons Clause; optional only |
| nkaz001/hftbacktest | MIT; defer crypto order book; NumPy conflict with TradeLab |
| locupleto/mcp-strategy-research-db | database reference; MIT stated, LICENSE not found |
| ofekharpaz/MCP-backtesting-tool | SQL/reporting reference; license not found |
| kernc/backtesting.py | AGPL v3; candle candidate, hedging/pending supported, constant spread |
| atilaahmettaner/tradingmcp | MIT; MCP/error/reporting reference; Python <3.14, MCP SDK <2 |
Candidates: NumPy/Numba, PyArrow, SQLite, Parquet; Optuna/QuantStats later. No copying from unverified licenses. Benchmark 500k candles for runtime, RAM and correctness.
