"""True range and simple-average ATR reference."""
import numpy as np
from .ma import moving_average

def true_range(high,low,close):
    h,l,c = (np.asarray(x,dtype=np.float64) for x in (high,low,close))
    if any(x.ndim != 1 or x.shape != c.shape or not np.isfinite(x).all() for x in (h,l,c)):
        raise ValueError("Invalid OHLC series")
    if np.any(h < l) or np.any(c < l) or np.any(c > h):
        raise ValueError("Invalid OHLC range")
    out = np.full(len(c),np.nan)
    out[1:] = np.maximum(h[1:]-l[1:],np.maximum(abs(h[1:]-c[:-1]),abs(l[1:]-c[:-1])))
    return out

def atr(high,low,close,period=14):
    tr = true_range(high,low,close)
    out = np.full(len(tr),np.nan)
    out[1:] = moving_average(tr[1:],period)
    return out
