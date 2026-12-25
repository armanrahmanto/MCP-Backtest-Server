# Research library exchange
Forex-EA-Lab is the canonical reusable strategy/indicator library. The backtest server owns data, jobs and execution. The ChatGPT client reads and writes GitHub using its authorized connector; the worker receives source only, never GitHub credentials.

## Export contract
For a completed research job, retrieve result_get(job_id). Save exact submitted Python source and a JSON record containing job ID, dataset, algorithm, category, version, SHA-256 of UTF-8 source, parameters, result and timestamps. Record engine revision when known, otherwise null. Legacy metadata remains null. Never export raw candles, credentials or caches. Keep failed experiments labeled separately. A source hash identifies code, not dataset content or native MT parity.

Suggested Forex-EA-Lab location: research/<category>/<algorithm>/<version>/ with README, reference.py and results/<job_id>.json. Respect existing repository structure and experiment branch rules; do not overwrite a different source under the same version. Do not promote research evidence to native MQL TESTED or STABLE.

## Reuse
Read existing reference and spec, submit exact source through research_run with metadata, retrieve result_get, record evidence. Preserve source timing, indicator semantics, and execution assumptions. No automatic GitHub writes from the server.
