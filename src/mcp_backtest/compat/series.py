"""Chronological arrays; shift is relative to an explicit evaluation bar."""
from enum import IntEnum
import numpy as np

class Price(IntEnum):
    CLOSE = 0
    OPEN = 1
    HIGH = 2
    LOW = 3
    MEDIAN = 4
    TYPICAL = 5
    WEIGHTED = 6

def applied_price(open_, high, low, close, mode=Price.CLOSE):
    o,h,l,c = (np.asarray(x,dtype=np.float64) for x in (open_,high,low,close))
    if any(x.ndim != 1 or x.shape != c.shape for x in (o,h,l,c)):
        raise ValueError("OHLC shape mismatch")
    mode = Price(mode)
    if mode == Price.CLOSE: return c
    if mode == Price.OPEN: return o
    if mode == Price.HIGH: return h
    if mode == Price.LOW: return l
    if mode == Price.MEDIAN: return (h+l)/2
    if mode == Price.TYPICAL: return (h+l+c)/3
    return (h+l+2*c)/4

def at_shift(values, shift=0, *, bar=None):
    if not isinstance(shift,(int,np.integer)) or shift < 0:
        raise ValueError("Invalid shift")
    bar = len(values)-1 if bar is None else bar
    if not isinstance(bar,(int,np.integer)) or not 0 <= bar < len(values):
        raise IndexError("Invalid evaluation bar")
    if shift > bar:
        raise IndexError("Insufficient history")
    return values[bar-shift]
