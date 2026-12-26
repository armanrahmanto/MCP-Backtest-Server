# R6 production acceptance and QTrend KVO performance benchmark

Recorded 2026-12-26. **R6 production acceptance: PASS for the installed M1 execution and reporting scope.** QTrend KVO is a production performance reference, not a profitable strategy or native MetaTrader parity claim. Evidence retrieved from the two existing MCP result_get records; no job rerun. Historical R0–R5.1 evidence and accepted R5 tolerance remain unchanged.

## Deployment and provenance

- Deployed source: `4b8c1cd358ecb75a3732f6c04e90fbd16eaae92a` (R5.1). User terminal: queue empty, exact detached checkout, IMPORT PASS, six adapter tests PASS (0.209 s), two integration tests PASS (0.485 s), API/worker/tunnel active, DEPLOYMENT PASS. Connector refreshed. Observed server configuration: one worker, live trading disabled, timeout default/min/max 120/10/1800 s, default/max candles 500000/1000000, maximum history 10 years.
- Cached dataset: `dukascopy:XAU-USD:m1:BID:2025-12-01:2026-11-30`. BID OHLC, volume proxy from Dukascopy; M15 strategy, M1 execution, UTC timestamps.
- Jobs persisted with submitted source, params and results. Both completed with no error. Timings below derive from persisted epoch timestamps (seconds); not isolated engine-loop timings.

| Evidence | Job ID | Source SHA256 | Timeout |
|---|---|---|---:|
| R6 installed-module smoke | ec119e91797b4434af4a13ff9cc6493c | 03b99a044e334f7aebdcb738e37360af0a9b830e6f2aa14ff73bd464c3fcfb28 | 120 s |
| QTrend KVO R5.1 execution | 08c306f6a8604418a2a8df775cf16a7d | f9f019951f2b444e54525dee9aa42a236fa419549ff4dee42b77c04238c67d21 | 600 s |

## R6 acceptance

Smoke imports installed Broker, MarginSpec, prepare_m1, execute_m1 and reporting_result in the production dynamic sandbox. First 1000 cached M1 rows; balance 10000, spread 0.2, tick size 0.01, tick value 1 per lot, lot 0.01, leverage 100, contract size 100. Synthetic buy signal every fifth strategy candle, explicit final close. Callback asserts execution timestamp >= strategy candle close.

| Criterion | Observed |
|---|---|
| Installed imports and execution | PASS |
| M1 / M15 candles | 1000 / 66 |
| Incomplete M15 / excluded boundary / source gaps | 1 / 1 / 1 |
| Signals / dispatched / censored / gap delayed | 14 / 14 / 0 / 0 |
| Closed trades / net P/L | 14 / +12.21 |
| Reporting sections | schema_version, statistics, trades, account, curves |
| Execution / queue | 5.943235 s / 0.118807 s |

R6 closes the installed execution/reporting smoke scope. R4 Signal Analyzer was source-tested and run in R5 dynamic integration (3545 signals, 9 horizons, 0.363 s); it is not independently exercised by this installed production smoke. No new signal analyzer acceptance, broker-specific behavior, tick replay, native MT4/5 parity, or comprehensive security audit is claimed. See [REPORTING_INTEGRATION.md](REPORTING_INTEGRATION.md), [SIGNAL_ANALYSIS.md](SIGNAL_ANALYSIS.md), and [M1_EXECUTION.md](M1_EXECUTION.md).

## QTrend KVO workload and parameters

Algorithm `qtrend-kvo-v2-m1-risk20`, category execution, version R5.1, dynamic Python reference, not a native EA parity test.

- M15 QTrend state: EMA(10) of median price and simple ATR(40) threshold. KVO EMA fast 29 / slow 34 / signal 16, using supplied BID volume proxy. Warmup 170 strategy candles; publish only a changed aligned nonzero QTrend/KVO direction with matching candle body and valid five-bar structural stop.
- Closed M15 signal, next available M1 open dispatch. Opposite signal closes existing position; single-position policy, fixed 0.01 lot, no forced end close or fixed TP. SL at structural extreme capped at 20% of current equity per entry, tick aligned. This is not an account drawdown ceiling or a guaranteed maximum loss; gaps can exceed the cap.
- Initial deposit USD 100; price spread 0.3, tick size 0.001, tick value USD 0.1 per lot, contract size 100, leverage 500, stop out level 50%, commission 0, min lot/step 0.01, max lot 100. These are modeled assumptions, not verified broker settings.
- Full history 2025-12-01 through 2026-11-30. All actual M1 candles processed by the existing Broker; strategy calculations once per M15 candle, no synthetic missing data, no future candle in signal/stop calculation. Fixed-spread M1 OHLC adverse-first modeled path is not real tick data.

## Performance baseline

| Metric | Observed |
|---|---:|
| M1 execution candles | 354401 |
| M15 strategy candles | 23632 |
| Incomplete M15 candles | 28 |
| Excluded boundary buckets | 0 |
| Source gaps | 277 |
| Signals / dispatched | 812 / 812 |
| Censored / gap-delayed | 0 / 4 |
| Worker execution (finished - started) | 15.107763767 s |
| Queue wait (started - created) | 0.252073526 s |
| Total elapsed (finished - created) | 15.359837294 s |
| Effective M1 throughput | 23458.20 candles/s |
| Per-job peak RSS | Not measured |

Execution timing includes job work (data loading, strategy, simulation and result handling), not just the broker loop. One observed cached-data run, single worker. The 15 closed trades and 797 rejections mean exposure is concentrated at the start of the dataset (last exit 2025-12-09 03:31:00Z); it is **not** a high-exposure margin workload. Preserve the [R0 baseline](REPORTING_BASELINE_CONTRACT.md) separately: same data but 3545 alternating trades held approximately 100 bars, legacy/margin loops 6.82084/125.18315 s, job times 12.145/130.634 s. Different strategies and reporting/execution paths; do not claim an apples-to-apples speedup or extrapolate against MT4/5 without controlled equivalence. R5 measured overhead tolerance remains accepted; no extra optimization implied.

## Results and account behavior

| Metric | Observed |
|---|---:|
| Initial deposit / final balance and equity | 100 / 7.062 |
| Closed trades / wins / losses | 15 / 1 / 14 |
| Net P/L / realized ROI | -92.938 / -92.938% |
| Gross profit / gross loss magnitude | 1.010 / 93.948 |
| Profit factor / win rate | 0.010751 / 6.6667% |
| Expected payoff | -6.195867 |
| Largest loss / average loss | -19.248 / -6.710571 |
| Maximum consecutive losses | 12 |
| Balance max DD | 92.938 (92.938%) |
| Equity peak / minimum | 127.660 / 7.062 |
| Equity max DD | 120.598 (94.4681%) |
| Recovery factor | -0.770643 |
| Orders rejected | 797 (98.1527% of 812 signals) |
| Invalid SL / stop out / account ruin | 0 / 0 / false |
| Max used margin / min free margin | 8.51821 / -1.30561 |
| Min margin level / max deposit load | 84.4433% / 118.4226% |
| Open positions / pending orders at end | 0 / 0 |
| Mean MAE / mean MFE (gross modeled USD) | -7.227667 / 9.656 |
| Min MAE / max MFE | -19.248 / 49.910 |
| Mean holding | 9544 s |
| SL / manual reversal exits | 10 / 5 |
| Buy trades / net | 8 / -39.780 |
| Sell trades / net | 7 / -53.158 |

Returned rejected-order event samples report insufficient_margin; the event list is truncated at 100, so not all rejection reasons are individually exposed. Account did not formally hit stop out or ruin, but the remaining equity could not support the configured minimum lot. All 15 trades occurred in December 2025; the rest of the year is not a representative sample of executed signals. Many trades experienced favorable excursions but closed in loss. This is a negative strategy result and a useful functional check of margin rejection and reporting, not a conclusion about all QTrend/KVO signals. Independent signal analysis is a separate follow-up if requested.

Trade detail output: 15/15, untruncated; event detail truncated. Account curve: 362049 observations, 714 returned, stride 512, pinned extrema/start/end; zero risk events or omitted risk events. Exact aggregates independent of downsampling. ATR excursion normalization null because ATR context was not supplied to the recorder. MAE/MFE and DD reflect the modeled OHLC quotes, not exact ticks.

### Closed trades (UTC, prices and modeled P/L rounded to 0.001)

| Ticket | Side | Entry | Exit | Entry price | Exit price | Reason | Net USD | MAE USD | MFE USD |
|---:|---|---|---|---:|---:|---|---:|---:|---:|
| 1 | buy | 2025-12-02 20:45:00Z | 2025-12-03 05:45:00Z | 4209.975 | 4207.005 | manual | -2.970 | -7.877 | 18.790 |
| 2 | sell | 2025-12-03 05:45:00Z | 2025-12-03 12:00:00Z | 4207.005 | 4208.805 | manual | -1.800 | -4.950 | 12.300 |
| 3 | buy | 2025-12-03 12:00:00Z | 2025-12-03 15:00:00Z | 4208.805 | 4209.815 | manual | 1.010 | -3.970 | 32.430 |
| 4 | sell | 2025-12-03 15:00:00Z | 2025-12-03 15:37:00Z | 4209.815 | 4229.063 | sl | -19.248 | -19.248 | 3.720 |
| 5 | buy | 2025-12-04 10:00:00Z | 2025-12-04 13:15:00Z | 4200.035 | 4187.285 | manual | -12.750 | -14.880 | 6.300 |
| 6 | sell | 2025-12-04 13:15:00Z | 2025-12-04 14:03:00Z | 4187.285 | 4200.133 | sl | -12.848 | -12.848 | 1.480 |
| 7 | buy | 2025-12-04 14:15:00Z | 2025-12-04 14:43:00Z | 4204.955 | 4194.677 | sl | -10.278 | -10.278 | 8.320 |
| 8 | sell | 2025-12-05 01:15:00Z | 2025-12-05 02:45:00Z | 4197.025 | 4205.248 | sl | -8.223 | -8.223 | 2.260 |
| 9 | buy | 2025-12-05 03:45:00Z | 2025-12-05 16:15:00Z | 4209.195 | 4203.235 | manual | -5.960 | -6.270 | 49.910 |
| 10 | sell | 2025-12-05 16:15:00Z | 2025-12-05 16:15:00Z | 4203.235 | 4208.621 | sl | -5.386 | -5.386 | 0.000 |
| 11 | buy | 2025-12-08 05:45:00Z | 2025-12-08 07:43:00Z | 4214.935 | 4210.626 | sl | -4.309 | -4.309 | 3.820 |
| 12 | sell | 2025-12-08 08:00:00Z | 2025-12-08 08:04:00Z | 4206.565 | 4210.012 | sl | -3.447 | -3.447 | 3.370 |
| 13 | buy | 2025-12-08 11:45:00Z | 2025-12-08 11:50:00Z | 4213.625 | 4210.867 | sl | -2.758 | -2.758 | 0.000 |
| 14 | sell | 2025-12-08 13:30:00Z | 2025-12-08 13:45:00Z | 4202.775 | 4204.981 | sl | -2.206 | -2.206 | 2.140 |
| 15 | buy | 2025-12-09 03:30:00Z | 2025-12-09 03:31:00Z | 4198.045 | 4196.280 | sl | -1.765 | -1.765 | 0.000 |

## Reuse and verification

Keep source/parameters/dataset/worker settings fixed when comparing performance; record queue and execution separately, margin exposure, trade and rejection counts, output configuration and resource metrics if available. Compare high-exposure workloads with R0 and this sparse-exposure workload with R6. Repeat only if needed for a material change; do not change engine or worker to chase this single measurement. No bulk market data, trading credentials, VPS modifications or new tests included in this documentation update.

### Exact submitted acceptance source (reference, not a new module)

```python
import numpy as np
from mcp_backtest.execution import Broker, MarginSpec
from mcp_backtest.execution.multitimeframe import prepare_m1, execute_m1
from mcp_backtest.reporting import reporting_result
def research(data, params):
    p=prepare_m1({k:v[:1000] for k,v in data.items()},15)
    s=np.zeros(len(p.close_time),dtype=np.int8)
    s[::5]=1
    b=Broker(10000,.2,.01,1,margin_spec=MarginSpec(100,100),record_trades=True,record_account=True)
    def signal(b,side,i,closed,ts):
        assert ts>=closed
        for t in list(b.positions): b.close(t)
        b.send(side,"market",.01)
    meta=execute_m1(b,p,s,signal)
    for t in list(b.positions): b.close(t)
    r=reporting_result(b,extra={"execution":meta})
    assert meta["execution_candles"]==1000 and b.closed
    return {"acceptance":"PASS","execution":meta,"trades":r["trades"],"net_profit":r["net_profit"],"reporting_sections":list(r["reporting"])}
```

### Exact submitted benchmark source (reference, not a new module)

Parameters: `{"spread":0.3,"maxloss":0.2}`. Source hash above identifies the persisted original; Markdown presentation preserves the code text apart from trailing whitespace.

```python
import numpy as np
from math import floor, ceil
from mcp_backtest.execution import Broker, MarginSpec
from mcp_backtest.execution.multitimeframe import prepare_m1, execute_m1
from mcp_backtest.reporting import reporting_result
def research(data,params):
    plan=prepare_m1(data,15)
    o,h,l,c,v=[plan.candles[k] for k in ('open','high','low','close','volume')]
    signals=np.zeros(len(c),dtype=np.int8)
    stops=np.zeros(len(c))
    count=0; ema=fast=slow=sig=0.; qtrend=kvo=published=0; sign=1; dm=cm=0.; tr=[]; lows=[]; highs=[]; prev_c=prev_hlc=0.
    for i in range(len(c)):
        hi,lo,cl,op,vol=map(float,(h[i],l[i],c[i],o[i],v[i]))
        new_dm=hi-lo; hlc=hi+lo+cl; med=(hi+lo)/2
        if count==0:
            ema=med; dm=cm=new_dm; sign=1
        else:
            ema += (med-ema)*2/11
            tr=(tr+[max(new_dm,abs(hi-prev_c),abs(lo-prev_c))])[-40:]
            atr=sum(tr)/40 if len(tr)==40 else 0.
            if count>=40:
                if cl>ema+atr: qtrend=1
                elif cl<ema-atr: qtrend=-1
            new_sign=1 if hlc>prev_hlc else -1 if hlc<prev_hlc else sign
            cm=(cm if new_sign==sign else dm)+new_dm
            dm=new_dm;sign=new_sign
            vf=vol*abs(2*((dm/cm if cm>0 else 1.)-1))*sign*100
            fast += (vf-fast)*2/30; slow += (vf-slow)*2/35
            line=fast-slow; sig += (line-sig)*2/17
            if line>sig: kvo=1
            elif line<sig: kvo=-1
        prev_c=cl;prev_hlc=hlc;count+=1
        lows=(lows+[lo])[-5:]; highs=(highs+[hi])[-5:]
        arrow=0;sl=0.
        if count>=170 and qtrend==kvo and qtrend!=0 and qtrend!=published:
            if qtrend*(cl-op)>0:
                candidate=min(lows) if qtrend==1 else max(highs)
                if qtrend*(cl-candidate)>0 and sum(tr)>0:
                    arrow=qtrend; sl=candidate;published=qtrend
        signals[i]=arrow
        stops[i]=sl
    spread=params['spread']
    b=Broker(100.,spread,.001,.1,commission=0.,min_lot=.01,max_lot=100.,lot_step=.01,margin_spec=MarginSpec(leverage=500,contract_size=100),stop_out_level=50,record_trades=True,record_account=True)
    invalid=0
    def signal(b,side,i,closed,ts):
        nonlocal invalid
        for ticket in list(b.positions):
            if b.positions[ticket][0].side!=side: b.close(ticket)
        if b.positions or b.account_ruin: return
        bid=b.bid
        risk=b.equity*params['maxloss']
        sl=stops[i]
        stop=(floor(sl/.001+1e-9) if side==1 else ceil(sl/.001-1e-9))*.001
        cap=(ceil((bid+spread-risk)/.001-1e-9) if side==1 else floor((bid+risk)/.001+1e-9))*.001
        stop=max(stop,cap) if side==1 else min(stop,cap)
        if (bid-stop if side==1 else stop-bid-spread)<=0: invalid+=1
        else: b.send(side,'market',.01,sl=stop,signal='QTrend KVO')
    meta=execute_m1(b,plan,signals,signal)
    return reporting_result(b,extra={'execution':meta,'invalid_sl':invalid,'risk_basis':'equity per entry; structural SL capped; gap may exceed cap','volume_proxy':'Dukascopy BID volume'})
```
