# R0 baseline and reporting result contract

Accepted 2026-12-26 for the existing single-symbol OHLC engine. This is a reference for additive R1–R5 implementation, not native MT4/5 parity or a profitability claim.

## Frozen evidence

Production deployment SHA: 56ad5ab05e8b98612216f19729cc17c177e948b3 (user terminal: queue empty, 23/23 tests passed, all three services active). The Broker class fingerprint in the golden and post-deployment margin jobs is identical: 935de7ebaf1f1c5d161d883892eb79df196ec5599550d27dbe22ba726d568744. Earlier account margin smoke 4d8cee5e870147f3b94affde9aa1990a: 9/9 PASS. Local regression on timeout candidate: 23/23 plus 9/9 account margin. API reports one worker and wall-clock timeout default/min/max 120/10/1800s.

| Evidence | Job ID | Source SHA256 |
|---|---|---|
| Golden legacy | fb0f2541f1554f1089f63a660df4ef1c | 1cb2f6bfd2925fab6f2b7168de870a3b91daa415a73cef1e6f0d5e1a2c5b4ee1 |
| Legacy benchmark | 121654e331e148b1b61f62f696021b07 | c2a4de42f1673007ce5b2c31832e4e92d1d7b2b458c300cd957d45ef8f06494a |
| Margin benchmark | e1b1899b56ed4958a387b53bb7cfd26c | 021b4d881b3dcc50982d126d59faa4609c985ae80b517c0d66badbb147f7e16b |
| Combined timeout failure | f9b116eeae454065903070a0090b7244 | e4d4d59c4813ff62fda5a264f88aeb6104309227adcb36a982cec05000d67d53 |

Golden fixture: Broker(1000,1,1,1,0.5); no trades before execution; buy at bid 100, close at bid 105; buy again, close at bid 104. Actual closed tuples: [[1,101,105,3],[2,106,104,-3]]. Actual summary:
```json
{
  "schema_version": 1,
  "initial_balance": 1000,
  "balance": 1000,
  "equity": 1000,
  "trades": 2,
  "wins": 1,
  "losses": 1,
  "breakeven": 0,
  "gross_profit": 3,
  "gross_loss": 3,
  "net_profit": 0,
  "profit_factor": 1,
  "win_rate": 50,
  "expected_payoff": 0,
  "drawdown": 3.5,
  "open_positions": 0,
  "pending_orders": 0,
  "drawdown_model": "marked_equity_not_intrabar"
}
```
Empty summary: zero trades/wins/losses/breakeven/gross profit/gross loss/net profit/drawdown; profit_factor, win_rate, expected_payoff null, balance/equity 1000. No forced closure beyond fixture strategy.

## Real-data performance baseline

Dataset key dukascopy:XAU-USD:m1:BID:2025-12-01:2026-11-30, 354401 candles. Parameters: initial balance 10000, fixed price spread 0.2, tick size 0.01, tick value 1, commission 0, lot 0.01; one position generally held for 100 consecutive bars, alternating buy/sell at bar close, explicit final close. MarginSpec(100,100) in margin mode only. Same strategy loop; legacy observed before timeout deployment, margin after; same documented engine source, margin fingerprint matches golden. Compare future timings within each mode with identical source/parameters/data and controlled repeated runs; this single-run evidence is not a statistical performance guarantee. Output size below is compact ASCII reserialization of returned result (not original runner bytes or full envelope).

| Metric | Legacy | Margin |
|---|---:|---:|
| Loop seconds | 6.82083759829402 | 125.18315191753209 |
| Job execution seconds | 12.145063161849976 | 130.63429188728333 |
| Peak RSS KiB (whole process) | 176284 | 175640 |
| Result compact bytes | 548 | 836 |
| Trades | 3545 | 3545 |
| Wins / losses | 1761 / 1784 | 1761 / 1784 |
| Net realized P/L | 120.61400000062349 | 120.61400000062349 |
| Ending balance/equity | 10120.614000000714 | 10120.614000000714 |
| Nominal sampled equity DD | 1340.6719999999223 | 1345.921999999924 |

Margin minimum equity 9159.976000000152; no margin rejection, stop out or ruin; margin benchmark ran beyond the old 120s cap and completed with requested 600s. This proves longer-budget completion, not actual enforcement of the upper 1800s deadline. Earlier combined job timed out; retain failure. Margin observed path incurs considerably more processing (~18.35x on this continuously exposed workload); do not generalize to all strategy workloads. Existing test coverage is functional, not exact native tick equivalence.

## Result contract (R1 onward)

- Preserve default Broker.summary() schema_version=1 and all existing keys/semantics; preserve Broker.closed tuple layout and ordering (ticket, entry, exit, net P/L). No new required constructor/Bar arguments. Keep job API and result_get envelope unchanged. Explicit opt-in helpers/configuration only; R1 initially pure post-processing of existing closed records, no edit to fill logic. Later reporting may be requested as an additive nested `reporting` result object with its own `schema_version: 1` and optional `statistics`, `trades`, `account`, `curves` keys. Do not return unsolicited detailed histories. Signal analyzer independent and returns a separately versioned result.
- All P/L/margin/equity/fees are deposit currency, prices are instrument quotes, points explicitly define point size (tick size if only tick size available; do not label tick count as broker points without metadata). Legacy gross_profit/gross_loss aggregate signed closed net trade outcomes (gross_loss magnitude positive), while per-trade gross P/L before commission is a different measure; explicitly name both. ROI realized = closed net P/L / initial balance * 100; equity return distinct. Open positions and accrued entry costs can cause balance change to differ from closed net P/L; do not silently close or reconcile by invention.
- Timestamps UTC epoch seconds, known candle timestamp not exact tick time; preserve ordered modeled events in candle. Missing timestamps/metadata and undefined ratios null, no NaN/Infinity. Trade signed losses vs loss magnitude explicit. Breakeven breaks streak. No zero-margin ratio; null if denominator invalid. Tie/empty behavior deterministic and documented. Keep legacy outputs as-is even if optional reporting has richer semantics.
- Fixed spread on BID OHLC; long entry ask/exit bid and short entry bid/exit ask. Legacy equity samples vs adverse-first margin path differ; no reconstructed ticks, no guaranteed worst case, no native parity. MAE/MFE based only on observed quotes in position lifetime. Report gross/net fee basis consistently; ATR uses causal input. Signal at closed candle, next open reference by default, label ambiguity/censored samples; no future data in entry or filter.
- Compute exact aggregates on all available observations, not curve sampling. Bounded response target <=1000 points per curve, <=100 detail trades; preserve material extrema or state truncation and keep exact scalar extrema. Worker cap 1 MiB, one worker, resource controls unchanged; strict finite JSON and explicit optional detail truncation. No extra candle pass for R1. R5 benchmark proposals remain <=5% reporting-off overhead and <=15% full reporting-on overhead against matching mode, repeated and documented; no claim before actual measurement.

R0 acceptance: golden fixture, baseline performance, deployment and compatibility contract documented. Proceed R1 Standard Statistics, keep prior result and engine unchanged.
