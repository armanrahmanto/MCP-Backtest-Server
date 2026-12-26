"""Closed-timeframe signals with execution on existing single-symbol M1 Broker."""
from dataclasses import dataclass
from operator import index
import numpy as np
from mcp_backtest.data.validation import MAX_CANDLES, FIELDS

TIMEFRAMES = (1,5,15,30,60,240,1440)


@dataclass(frozen=True)
class M1Plan:
    minutes: dict
    candles: dict
    timeframe_minutes: int
    close_time: np.ndarray
    execution_index: np.ndarray
    minute_count: np.ndarray
    complete: np.ndarray
    excluded_buckets: int
    gap_count: int


def prepare_m1(data, timeframe_minutes):
    """Aggregate UTC-aligned, nonempty buckets; never include an unconfirmed tail."""
    tf=index(timeframe_minutes)
    if tf not in TIMEFRAMES:
        raise ValueError("Unsupported strategy timeframe")
    n=len(data["timestamp"])
    if not 0<n<=MAX_CANDLES:
        raise ValueError("Invalid M1 candle count")
    minutes={}
    for key in FIELDS:
        a=np.asarray(data[key])
        if a.shape!=(n,) or a.dtype.kind not in "iuf" or not np.isfinite(a).all():
            raise ValueError("Invalid M1 field: "+key)
        minutes[key]=a.view()
        minutes[key].flags.writeable=False
    ts=minutes["timestamp"]
    if (ts.dtype!=np.dtype("int64") or np.any(ts%60) or np.any(ts[1:]<=ts[:-1])
            or ts[0]<-62135596800 or ts[-1]>253402300799):
        raise ValueError("M1 requires increasing UTC minute-open integer timestamps")
    o,h,l,c,v=(minutes[key] for key in FIELDS[1:])
    if np.any(l<=0) or np.any(h<np.maximum(o,c)) or np.any(l>np.minimum(o,c)) or np.any(v<0):
        raise ValueError("Invalid M1 OHLCV")
    period=tf*60
    bucket=(ts//period)*period
    starts=np.r_[0,np.flatnonzero(bucket[1:]!=bucket[:-1])+1]
    ends=np.r_[starts[1:],n]
    boundary=bucket[starts]+period
    # An observed later bucket confirms closure; otherwise require final minute
    # to reach the nominal end. No synthetic bars for missing/trading-closed minutes.
    keep=(ends<n)|(ts[ends-1]+60>=boundary)
    keep[0]&=ts[0]==bucket[0]  # unknown leading history
    counts=ends-starts
    if tf==1:
        candles=dict(minutes)
    else:
        candles=dict(timestamp=bucket[starts][keep],open=o[starts][keep],
                     high=np.maximum.reduceat(h,starts)[keep],low=np.minimum.reduceat(l,starts)[keep],
                     close=c[ends-1][keep],volume=np.add.reduceat(v.astype(float,copy=False),starts)[keep])
    return M1Plan(minutes,candles,tf,boundary[keep],ends[keep],counts[keep],
                  counts[keep]==tf,int(np.count_nonzero(~keep)),int(np.count_nonzero(np.diff(ts)>60)))


def execute_m1(broker, plan, signals, on_signal, *, on_minute_open=None):
    """Dispatch nonzero confirmed signals at the first available next M1 open.

    Callbacks: on_signal(broker, direction, strategy_index, close_time, execution_time)
    and optional on_minute_open(broker, minute_index, execution_time), before signal.
    Neither receives the current minute's high, low or close. Caller proves signal
    and callback causality. No implicit closure at the end.
    """
    if not callable(on_signal) or (on_minute_open is not None and not callable(on_minute_open)):
        raise ValueError("Invalid execution callback")
    s=np.asarray(signals)
    if s.shape!=plan.close_time.shape or not np.isin(s,(-1,0,1)).all():
        raise ValueError("Require aligned -1/0/+1 closed-candle signals")
    s=s.astype(np.int8,copy=True)
    actions=np.flatnonzero(s)
    entries=plan.execution_index[actions]
    n=len(plan.minutes["timestamp"])
    cursor=delayed=0
    data=plan.minutes
    for i,(ts,o,h,l,c) in enumerate(zip(*(data[k] for k in FIELDS[:5]))):
        ts=int(ts)
        o,h,l,c=map(float,(o,h,l,c))
        signal_due=cursor<len(entries) and entries[cursor]==i
        if signal_due or on_minute_open is not None:
            # Existing pending/exit/risk rules at the opening quote precede
            # decisions. Reuse the public Broker API; no new fill logic.
            broker.bar(o,o,o,o,timestamp=ts)
            if on_minute_open is not None:
                on_minute_open(broker,i,ts)
            if signal_due:
                k=int(actions[cursor])
                closed_at=int(plan.close_time[k])
                on_signal(broker,int(s[k]),k,closed_at,ts)
                delayed+=int(ts>closed_at)
                cursor+=1
        broker.bar(o,h,l,c,timestamp=ts)
    return dict(model="m1_ohlc_execution",strategy_timeframe_minutes=plan.timeframe_minutes,
                execution_timeframe_minutes=1,execution_candles=n,strategy_candles=len(s),
                incomplete_strategy_candles=int(np.count_nonzero(~plan.complete)),
                excluded_boundary_buckets=plan.excluded_buckets,source_gap_count=plan.gap_count,
                signals=len(actions),dispatched_signals=cursor,censored_signals=len(actions)-cursor,
                gap_delayed_signals=delayed)
