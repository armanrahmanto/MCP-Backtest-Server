"""Chronological reference oscillators; warmup is NaN."""
import numpy as np
from .ma import moving_average, Method

def macd(values, fast=12, slow=26, signal=9):
    if not 0 < fast < slow:
        raise ValueError("Require 0 < fast < slow")
    if not isinstance(signal,(int,np.integer)) or signal < 1:
        raise ValueError("Invalid signal period")
    main = moving_average(values,fast,Method.EMA)-moving_average(values,slow,Method.EMA)
    line = np.full(len(main),np.nan)
    if len(main) >= slow:
        line[slow-1:] = moving_average(main[slow-1:],signal)
    return main,line

def osma(values, fast=12, slow=26, signal=9):
    main,line = macd(values,fast,slow,signal)
    return main-line

def rsi(values, period=14):
    x = np.asarray(values,dtype=np.float64)
    if x.ndim != 1 or not np.isfinite(x).all() or not isinstance(period,(int,np.integer)) or period < 1:
        raise ValueError("Invalid RSI input")
    out = np.full(len(x),np.nan)
    if len(x) <= period:
        return out
    d = np.diff(x)
    gain,loss = np.maximum(d,0),np.maximum(-d,0)
    g,l = gain[:period].mean(),loss[:period].mean()
    for i in range(period,len(x)):
        if i > period:
            g = (g*(period-1)+gain[i-1])/period
            l = (l*(period-1)+loss[i-1])/period
        out[i] = 100*g/(g+l) if g+l > 0 else 50.
    return out
