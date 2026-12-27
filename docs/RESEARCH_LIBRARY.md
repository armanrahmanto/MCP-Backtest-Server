# Research library exchange
Forex-EA-Lab is the canonical reusable strategy/indicator library. The backtest server owns data, jobs and execution. The ChatGPT client reads and writes GitHub using its authorized connector; the worker receives source only, never GitHub credentials.

## Export contract
For a completed research job, retrieve result_get(job_id). Save exact submitted Python source and a JSON record containing job ID, dataset, algorithm, category, version, SHA-256 of UTF-8 source, parameters, result and timestamps. Record engine revision when known, otherwise null. Legacy metadata remains null. Never export raw candles, credentials or caches. Keep failed experiments labeled separately. A source hash identifies code, not dataset content or native MT parity.

Suggested Forex-EA-Lab location: research/<category>/<algorithm>/<version>/ with README, reference.py and results/<job_id>.json. Respect existing repository structure and experiment branch rules; do not overwrite a different source under the same version. Do not promote research evidence to native MQL TESTED or STABLE.

## Reuse
Read existing reference and spec. Prefer the local registry workflow below; direct research_run remains supported for experiments and older deployments. Preserve source timing, indicator semantics, and execution assumptions. No automatic GitHub writes from the server.

## Registry workflow (L4)
Identity is the exact tuple (category, algorithm, version). Source SHA-256 is computed over UTF-8 bytes without newline normalization. Versions are explicit strings, not inferred latest versions.
1. Discover with algorithm_list; use algorithm_get for exact source and hash. If absent, inspect Forex-EA-Lab research paths on the appropriate branch and read reference.py and README at a pinned commit.
2. Register exact source using algorithm_register. Compare returned hash with the reference source hash when recorded. A conflict requires investigation or a new version; never silently overwrite.
3. Execute using research_run_registered with explicit dataset, category, algorithm, version, parameters and timeout. Retrieve result_get and verify the job source hash matches the registered hash.
4. For a reusable new experiment, export exact job source and evidence using the existing export contract. Register explicitly after review. Record repository, commit, path and source hash in the reference README or evidence record.
5. Maintain a concise index in research/README.md on the relevant research branch. Keep indicator-only references distinct from executable research entrypoints; registration alone does not imply executable compatibility or native MQL validation.

No background sync, GitHub credentials on VPS, automatic version promotion, or automatic import of legacy sources. A registry miss is not evidence that a strategy does not exist in GitHub. Do not reimplement an existing exact reference merely to run it again.
