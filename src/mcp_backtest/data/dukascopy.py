"""Fetch historical closed-date candles through the upstream downloader."""
from datetime import date, datetime, time, timedelta, timezone
from tempfile import TemporaryDirectory
import pandas as pd
import pyarrow as pa
import numpy as np
from .validation import validate_candles, FIELDS

INTERVALS = {"m1": 60, "h1": 3600, "d1": 86400}

def fetch_candles(cache, tmp_dir, symbol, timeframe, start, end, side="BID"):
    from dukascopy_downloader import Downloader, load
    if timeframe not in INTERVALS or side not in ("BID", "ASK"):
        raise ValueError("Unsupported timeframe or price side")
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if first > last or last >= datetime.now(timezone.utc).date():
        raise ValueError("Require historical inclusive dates")
    try:
        anniversary = first.replace(year=first.year + 10)
    except ValueError:
        anniversary = first.replace(year=first.year + 10, day=28)
    if last >= anniversary:
        raise ValueError("History exceeds ten years")
    seconds = INTERVALS[timeframe]
    if ((last-first).days+1)*86400//seconds > 1_000_000:
        raise ValueError("Requested range may exceed candle limit; split range")
    lo = datetime.combine(first, time.min, timezone.utc)
    hi = datetime.combine(last+timedelta(days=1), time.min, timezone.utc)
    with TemporaryDirectory(dir=tmp_dir, prefix="duka-") as stage:
        dl = Downloader(stage, workers=2, rate_limit=4, max_retries=3, progress=False)
        codes = dl.resolve_symbols([symbol])
        if len(codes) != 1:
            raise ValueError("Require one instrument")
        code = codes[0]
        key = f"dukascopy:{code}:{timeframe}:{side}:{start}:{end}"
        try:
            with cache.lease(key) as path:
                import pyarrow.parquet as pq
                table = pq.read_table(path)
                meta = validate_candles(table)
                gaps = np.diff(table["timestamp"].to_numpy())
                return {"key": key, **meta, "gap_count": int(np.count_nonzero(gaps > seconds)),
                        "irregular_intervals": int(np.count_nonzero(gaps % seconds)),
                        "source": "dukascopy", "side": side, "timezone": "UTC", "cache_hit": True}
        except KeyError:
            pass
        result = dl.download_series(code, tf=timeframe, start=lo, end=hi, side=side)
        if not result.ok or result.not_yet_published:
            raise RuntimeError("Incomplete download: "+result.summary())
        df = load(stage, code, timeframe, start=lo, end=hi, side=side)
        if df.empty:
            raise ValueError("No candles returned")
        ts = pd.to_datetime(df["time"], utc=True).dt.as_unit("s").astype("int64").to_numpy()
        mask = (ts >= int(lo.timestamp())) & (ts < int(hi.timestamp()))
        table = pa.table({"timestamp": ts[mask], **{
            name: df[name].to_numpy()[mask] for name in FIELDS[1:]}})
        meta = validate_candles(table)
        gaps = np.diff(table["timestamp"].to_numpy())
        key = f"dukascopy:{code}:{timeframe}:{side}:{start}:{end}"
        cache.put(key, table)
        return {"key": key, **meta, "gap_count": int(np.count_nonzero(gaps > seconds)),
                "irregular_intervals": int(np.count_nonzero(gaps % seconds)),
                "source": "dukascopy", "side": side, "timezone": "UTC", "cache_hit": False}
