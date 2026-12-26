# R4 Independent Signal Analyzer

`mcp_backtest.research.signal_analysis.analyze_signals` does not import Broker or determine orders. It measures directional signal quality, not account survival, profitability or native MT4/5 parity. Use existing research_run with this helper once deployed.

```python
import numpy as np
from mcp_backtest.research.signal_analysis import analyze_signals

def research(data, params):
    close = data["close"]
    # Illustrative causal closed-bar signal, not a recommended strategy.
    signals = np.r_[0, np.sign(np.diff(close))]
    return analyze_signals(data, signals, spread=params.get("spread", 0.2),
                           horizons=(1, 4, 16, 64), tp=2., sl=2.)
```

## Semantics

- Input aligned canonical timestamp (strictly increasing UTC integer seconds), positive finite BID OHLC, optional aligned volume (unused by forward labels), and -1 sell / 0 no signal / +1 buy array. Caller computes immutable causal signals and optional boolean filter and ATR using only information known at signal close. Analyzer does not generate signals or filters, or mutate inputs. Exact native/tick fill unavailable.
- Signal candle i is closed; entry reference candle i+1 open. Horizon h uses candles i+1 through i+h inclusive, directional return at close i+h. Does not include signal candle's high/low. Horizon counts available candles, not elapsed clock time (gaps retained). Incomplete right-edge windows excluded and explicitly censored per cohort/horizon, including signals on last candle with no reference.
- Raw signed move = direction × (future BID close minus entry BID). Cost-adjusted move = raw minus fixed spread, reflecting long ask entry/bid exit and short bid entry/ask exit. Quote-price move summaries and directional return % (raw denominator entry BID, cost-adjusted denominator executable entry) include mean/median/min/max; win/loss/breakeven counts and win rate (%) strictly positive over all valid samples. Raw vs cost-adjusted results expose spread effect; rerun with alternate spread for sensitivity. No commission, swap, slippage, sizing or margin inferred.
- Excursion per signal from future highs/lows over the specified window, clipped against zero entry reference: MAE <= 0, MFE >= 0. Raw and spread-adjusted summaries in quote units; cost-adjusted directional move and excursions optionally normalized by positive finite ATR at the SIGNAL candle (not future ATR). Nonpositive/nonfinite ATR unavailable and excluded only from ATR-normalized metrics/ATR targets, not normal returns. Subset denominators explicit. Empty samples yield null summaries/ratios, strict finite JSON. Overlapping labels allowed and dependent; no inference of independent trials.
- Optional `tp`/`sl` are positive distances in quote units or multiples of signal ATR (`target_unit="atr"`). Evaluate executable quote movement after spread. TP/SL hits (and mean candles to hit) count whether each level is ever reached by horizon, independently of opposite level. First-touch categories TP, SL, ambiguous, neither are mutually exclusive, for valid targets only. If both levels reached in same candle, opening quote resolves any already-crossed level, otherwise ambiguity stays explicit. Do not invent tick order, fill price or trading P/L. Time-to-hit is candle count starting 1 at entry, not precise seconds.
- Each horizon reports baseline all/buy/sell and optional filtered all/buy/sell, exact signal/valid/censored counts, frequency per 100 candles and number filtered out. Comparison is same dataset, signal array, reference and spread. Filter mask must be a precomputed causal boolean array aligned with input; do not use forward labels to choose it.

## Chronological split

`start` inclusive, `end` exclusive (default all data). Both signal selection and forward windows are bounded by the same interval, so training labels cannot extend into holdout. For candidate selection evaluate only `end=cut`; freeze chosen parameters and filter, then evaluate `start=cut` once. If causal prehistory is used for holdout signals, it must be prefix-invariant; alternatively use existing optimizer cold-start slices. Analyzer performs no tuning and cannot prove caller causality. Test the actual indicator separately by changing/removing future candles and comparing prefix signals, not prefix forward labels. No optimizer behavior changed.

## Resource limits

At most 1,000,000 input candles, 100,000 signals per evaluation window (reject, no silent truncation), 16 distinct horizons, maximum 256 candles/horizon. Defaults 1,2,4,8,16,32,64,128,256. Vectorized incremental excursion and first-touch arrays, one forward offset at a time; memory O(candles + signals), no signal×horizon×candle matrix, no repeated full scan per signal. Work O(signals × maximum horizon) plus bounded cohort summaries; aggregate-only results, no per-signal detail history. No extra data fetch, new service or MCP endpoint. Signal CPU/memory benchmarking and whole-job response budget remain R5.

## Acceptance

Local Python 3.12 pinned source/test hashes matched before changes. Five focused unit fixtures PASS: next-open/horizons/tail censoring, spread/long-short/ATR excursion, ambiguous and gap-open targets, filters/flat/ATR missing, causal prefix and split isolation, bounds and strict JSON. Existing optimizer tests 3/3 PASS (8 total). No unrelated engine regression/benchmark repeated; Broker untouched. R5 integration/performance, R6 installed deployment remain pending.
