"""Reference MA formulas; NaN denotes unavailable warmup values."""
from enum import IntEnum
import numpy as np

class Method(IntEnum):
    SMA = 0
    EMA = 1
    SMMA = 2
    LWMA = 3

def moving_average(values, period, method=Method.SMA):
    x = np.asarray(values,dtype=np.float64)
    if x.ndim != 1 or not isinstance(period,(int,np.integer)) or period < 1:
        raise ValueError("Invalid series or period")
    if not np.isfinite(x).all():
        raise ValueError("MA input must be finite")
    method = Method(method)
    out = np.full(len(x),np.nan)
    if len(x) < period:
        return out
    if method == Method.SMA:
        sums = np.concatenate(([0.],np.cumsum(x)))
        out[period-1:] = (sums[period:]-sums[:-period])/period
    elif method == Method.LWMA:
        weights = np.arange(1,period+1,dtype=np.float64)
        out[period-1:] = np.convolve(x,weights[::-1],mode="valid")/weights.sum()
    elif method == Method.EMA:
        # First-price seed; hide warmup, retain recursive state.
        alpha = 2./(period+1)
        prev = x[0]
        for i in range(1,len(x)):
            prev = alpha*x[i]+(1-alpha)*prev
            if i >= period-1:
                out[i] = prev
        if period == 1:
            out[0] = x[0]
    else:
        out[period-1] = x[:period].mean()
        for i in range(period,len(x)):
            out[i] = (out[i-1]*(period-1)+x[i])/period
    return out
