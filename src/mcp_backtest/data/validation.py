"""Validate canonical OHLCV candles; timestamps are UTC epoch seconds."""
import numpy as np
import pyarrow as pa

FIELDS = ("timestamp", "open", "high", "low", "close", "volume")
MAX_CANDLES = 1_000_000

def validate_candles(table: pa.Table, *, max_candles: int = MAX_CANDLES) -> dict:
    n = len(table)
    if not 0 < n <= min(max_candles, MAX_CANDLES):
        raise ValueError("Invalid candle count")
    if any(name not in table.column_names for name in FIELDS):
        raise ValueError("Missing OHLCV fields")
    for name in FIELDS:
        if table[name].null_count:
            raise ValueError(f"Null values: {name}")
    if not pa.types.is_int64(table["timestamp"].type):
        raise ValueError("Timestamp must be int64 UTC epoch seconds")
    ts = table["timestamp"].to_numpy()
    if np.any(ts[1:] <= ts[:-1]):
        raise ValueError("Timestamps must be strictly increasing")
    o, h, l, c, v = (table[name].to_numpy() for name in FIELDS[1:])
    for x in (o, h, l, c, v):
        if x.dtype.kind not in "iuf" or not np.isfinite(x).all():
            raise ValueError("Non-finite or non-numeric OHLCV")
    if np.any(h < np.maximum(o, c)) or np.any(l > np.minimum(o, c)) or np.any(h < l):
        raise ValueError("Invalid OHLC range")
    if np.any(v < 0):
        raise ValueError("Negative volume")
    return {"candles": n, "start": int(ts[0]), "end": int(ts[-1])}
