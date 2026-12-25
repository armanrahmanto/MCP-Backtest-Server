"""Market extrema with newest-first tie handling."""
import numpy as np

def extreme_shift(values, count, start=0, *, bar=None, highest=True):
    x = np.asarray(values,dtype=float)
    bar = len(x)-1 if bar is None else bar
    if x.ndim != 1 or not all(isinstance(v,(int,np.integer)) for v in (count,start,bar)):
        raise ValueError("Invalid window")
    if count < 1 or start < 0 or bar >= len(x) or bar-start-count+1 < 0:
        raise IndexError("Insufficient history")
    end = bar-start+1
    window = x[end-count:end][::-1]
    if not np.isfinite(window).all():
        raise ValueError("Non-finite window")
    return start+int(np.argmax(window) if highest else np.argmin(window))

def highest_bar(values,count,start=0,*,bar=None):
    return extreme_shift(values,count,start,bar=bar)

def lowest_bar(values,count,start=0,*,bar=None):
    return extreme_shift(values,count,start,bar=bar,highest=False)

def stddev(values,period):
    """Population standard deviation around the SMA."""
    x = np.asarray(values,dtype=float)
    if x.ndim != 1 or not np.isfinite(x).all() or not isinstance(period,(int,np.integer)) or period < 1:
        raise ValueError("Invalid series or period")
    out = np.full(len(x),np.nan)
    if len(x) >= period:
        y = x-x[0]
        s = np.r_[0.,np.cumsum(y)]
        q = np.r_[0.,np.cumsum(y*y)]
        mean = (s[period:]-s[:-period])/period
        out[period-1:] = np.sqrt(np.maximum(0.,(q[period:]-q[:-period])/period-mean*mean))
    return out
