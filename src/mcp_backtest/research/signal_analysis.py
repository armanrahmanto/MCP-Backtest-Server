"""Forward labels for causal closed-candle signals; independent of the Broker."""
from json import dumps
from math import isfinite
from operator import index
import numpy as np

DEFAULT_HORIZONS = (1,2,4,8,16,32,64,128,256)
MAX_SIGNALS = 100_000
MAX_HORIZON = 256
MAX_HORIZONS = 16
MAX_CANDLES = 1_000_000


def _array(value,n,name):
    a=np.asarray(value)
    if a.shape!=(n,):
        raise ValueError("Misaligned "+name)
    return a


def _stats(x):
    if not len(x):
        return dict(mean=None,median=None,min=None,max=None)
    return dict(mean=float(np.mean(x)),median=float(np.median(x)),
                min=float(np.min(x)),max=float(np.max(x)))


def _accuracy(x):
    n=len(x)
    w=int(np.count_nonzero(x>0))
    l=int(np.count_nonzero(x<0))
    return dict(wins=w,losses=l,breakeven=n-w-l,win_rate_pct=100*w/n if n else None)


def _target_summary(first,tp_time,sl_time,valid,tp,sl):
    f=first[valid]
    n=len(f)
    a=tp_time[valid]
    b=sl_time[valid]
    targets=int(np.count_nonzero(a))
    stops=int(np.count_nonzero(b))
    return dict(valid=n,unavailable=len(first)-n,
                tp_hits=targets if tp is not None else None,
                sl_hits=stops if sl is not None else None,
                tp_hit_rate_pct=100*targets/n if n and tp is not None else None,
                sl_hit_rate_pct=100*stops/n if n and sl is not None else None,
                first_tp=int(np.count_nonzero(f==1)),first_sl=int(np.count_nonzero(f==-1)),
                ambiguous=int(np.count_nonzero(f==2)),neither=int(np.count_nonzero(f==0)),
                mean_candles_to_tp=float(np.mean(a[a>0])) if targets else None,
                mean_candles_to_sl=float(np.mean(b[b>0])) if stops else None)


def analyze_signals(data, signals, *, horizons=DEFAULT_HORIZONS, spread=0., atr=None,
                    tp=None, sl=None, target_unit="price", filter_mask=None, start=0, end=None):
    """Label immutable -1/0/+1 signals at candle close, starting at the next open.

    [start,end) bounds BOTH signals and forward labels, independently of any
    training/holdout parameter selection. All prices are BID, spread in quote units.
    """
    n=len(data["close"])
    start=index(start)
    end=n if end is None else index(end)
    if not 0<n<=MAX_CANDLES or not 0<=start<end<=n:
        raise ValueError("Invalid evaluation window")
    horizons=tuple(sorted(set(index(h) for h in horizons)))
    if not horizons or len(horizons)>MAX_HORIZONS or horizons[0]<1 or horizons[-1]>MAX_HORIZON:
        raise ValueError("Invalid horizons")
    if not isfinite(spread) or spread<0 or target_unit not in ("price","atr"):
        raise ValueError("Invalid cost or target unit")
    if any(v is not None and (not isfinite(v) or v<=0) for v in (tp,sl)):
        raise ValueError("Targets must be finite positive distances")
    spread=float(spread)
    tp=None if tp is None else float(tp)
    sl=None if sl is None else float(sl)
    window=slice(start,end)
    ts=_array(data["timestamp"],n,"timestamp")[window]
    if ts.dtype.kind not in "iu" or np.any(ts[1:]<=ts[:-1]):
        raise ValueError("Expected increasing UTC integer timestamps")
    o,h,l,c=(_array(data[k],n,k)[window].astype(float,copy=False) for k in ("open","high","low","close"))
    if (not all(np.isfinite(x).all() for x in (o,h,l,c)) or np.any(l<=0)
            or np.any(h<np.maximum(o,c)) or np.any(l>np.minimum(o,c))):
        raise ValueError("Expected valid positive OHLC")
    if "volume" in data:
        _array(data["volume"],n,"volume")
    direction=_array(signals,n,"signals")[window]
    if not np.isin(direction,(-1,0,1)).all():
        raise ValueError("Signals must be -1, 0 or 1")
    ids=np.flatnonzero(direction)
    if len(ids)>MAX_SIGNALS:
        raise ValueError("Maximum 100000 signals per evaluation window")
    sides=direction[ids].astype(np.int8)
    selected=None
    if filter_mask is not None:
        mask=_array(filter_mask,n,"filter_mask")
        if mask.dtype.kind!="b":
            raise ValueError("Filter must be boolean")
        selected=mask[window][ids]
    # Signals on final candle have no entry; count them as censored.
    k=int(np.searchsorted(ids,len(c)-1))
    entries=ids[:k]+1
    side=sides[:k]
    bid=o[entries]
    entry=bid+np.where(side==1,spread,0.)
    av=np.full(k,np.nan) if atr is None else _array(atr,n,"atr")[window][ids[:k]].astype(float)
    atr_ok=np.isfinite(av)&(av>0)
    mae=np.zeros(k)
    mfe=np.zeros(k)
    targets=tp is not None or sl is not None
    if targets:
        target_valid=atr_ok if target_unit=="atr" else np.ones(k,dtype=bool)
        scale=np.where(target_valid,av,1.) if target_unit=="atr" else 1.
        tp_dist=np.full(k,np.inf) if tp is None else np.broadcast_to(float(tp)*scale,(k,))
        sl_dist=np.full(k,np.inf) if sl is None else np.broadcast_to(float(sl)*scale,(k,))
        first=np.zeros(k,dtype=np.int8)
        tp_time=np.zeros(k,dtype=np.int16)
        sl_time=np.zeros(k,dtype=np.int16)

    cohorts={"baseline":np.ones(len(ids),dtype=bool)}
    if selected is not None:
        cohorts["filtered"]=selected
    groups={name:{label:mask&side_mask for label,side_mask in
             (("all",np.ones(len(ids),dtype=bool)),("buy",sides==1),("sell",sides==-1))}
            for name,mask in cohorts.items()}
    counts={name:{label:int(mask.sum()) for label,mask in g.items()} for name,g in groups.items()}
    rows=[]
    wanted=set(horizons)
    for step in range(1,horizons[-1]+1):
        m=int(np.searchsorted(entries,len(c)-step,side="right"))
        j=entries[:m]+step-1
        d=side[:m]
        base=bid[:m]
        favorable=np.where(d==1,h[j]-base,base-l[j])
        adverse=np.where(d==1,l[j]-base,base-h[j])
        np.maximum(mfe[:m],favorable,out=mfe[:m])
        np.minimum(mae[:m],adverse,out=mae[:m])
        if targets:
            th=(favorable-spread>=tp_dist[:m])&target_valid[:m]
            sh=(adverse-spread<=-sl_dist[:m])&target_valid[:m]
            t=tp_time[:m]
            z=sl_time[:m]
            t[(t==0)&th]=step
            z[(z==0)&sh]=step
            status=first[:m]
            new=(status==0)&(th|sh)
            # At the opening quote the order is known. Otherwise simultaneous
            # high/low touches have unknown intrabar order.
            at_open=d*(o[j]-base)-spread
            decision=np.where(th&sh,np.where(at_open>=tp_dist[:m],1,
                     np.where(at_open<=-sl_dist[:m],-1,2)),np.where(th,1,-1))
            status[new]=decision[new]
        if step not in wanted:
            continue
        raw=d*(c[j]-base)
        net=raw-spread
        raw_pct=100*raw/base
        net_pct=100*net/entry[:m]
        net_mae=np.minimum(0.,mae[:m]-spread)
        net_mfe=np.maximum(0.,mfe[:m]-spread)
        row={"horizon":step}
        for name,g in groups.items():
            result={}
            for label,mask in g.items():
                keep=mask[:m]
                valid=int(keep.sum())
                r=raw[keep]
                v=net[keep]
                eligible=keep&atr_ok[:m]
                a=av[:m][eligible]
                out=dict(signals=counts[name][label],valid=valid,censored=counts[name][label]-valid,
                         raw_accuracy=_accuracy(r),cost_adjusted_accuracy=_accuracy(v),
                         raw_move=_stats(r),cost_adjusted_move=_stats(v),
                         raw_return_pct=_stats(raw_pct[keep]),cost_adjusted_return_pct=_stats(net_pct[keep]),
                         raw_mae=_stats(mae[:m][keep]),raw_mfe=_stats(mfe[:m][keep]),
                         cost_adjusted_mae=_stats(net_mae[keep]),cost_adjusted_mfe=_stats(net_mfe[keep]),
                         atr=dict(valid=len(a),move=_stats(net[eligible]/a),
                                  mae=_stats(net_mae[eligible]/a),mfe=_stats(net_mfe[eligible]/a)))
                if targets:
                    out["targets"]=_target_summary(first[:m][keep],tp_time[:m][keep],sl_time[:m][keep],
                                                   target_valid[:m][keep],tp,sl)
                result[label]=out
            row[name]=result
        rows.append(row)
    frequencies={name:{label:dict(signals=count,per_100_candles=100*count/len(c))
                       for label,count in g.items()} for name,g in counts.items()}
    result=dict(schema_version=1,model="bid_ohlc_fixed_spread",reference="closed_signal_next_open",
                window=dict(start=start,end=end,candles=len(c),first_timestamp=int(ts[0]),last_timestamp=int(ts[-1])),
                spread=spread,targets=dict(tp=tp,sl=sl,unit=target_unit),overlapping_signals=True,
                signal_frequency=frequencies,filtered_out=None if selected is None else int(len(ids)-selected.sum()),
                horizons=rows)
    dumps(result,allow_nan=False)
    return result
