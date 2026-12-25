"""Fetch historical closed-date candles through the upstream downloader."""
from datetime import date, datetime, time, timedelta, timezone
from tempfile import TemporaryDirectory
from pathlib import Path
import shutil
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pyarrow.compute as pc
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
    if shutil.disk_usage(tmp_dir).free < 2_000_000_000:
        raise RuntimeError("Insufficient download disk reserve")
    with TemporaryDirectory(dir=tmp_dir, prefix="duka-") as stage:
        dl = Downloader(stage, workers=2, rate_limit=4, max_retries=3, progress=False)
        codes = dl.resolve_symbols([symbol])
        if len(codes) != 1:
            raise ValueError("Require one instrument")
        code = codes[0]
        key = f"dukascopy:{code}:{timeframe}:{side}:{start}:{end}"
        prefix = f"dukascopy:{code}:{timeframe}:{side}:"
        parts = []
        missing = [(first, last)]
        reused = 0
        for old_key, *_ in cache.catalog():
            if not old_key.startswith(prefix):
                continue
            a, b = map(date.fromisoformat, old_key[len(prefix):].split(":"))
            remaining = []
            for x, y in missing:
                p, q = max(a,x), min(b,y)
                if p > q:
                    remaining.append((x,y))
                    continue
                with cache.lease(old_key) as path:
                    table = pq.read_table(path)
                part = slice_dates(table,p,q)
                if len(part):
                    parts.append(part)
                    reused += len(part)
                if x < p:
                    remaining.append((x,p-timedelta(days=1)))
                if q < y:
                    remaining.append((q+timedelta(days=1),y))
            missing = remaining
            if not missing:
                break
        for a,b in missing:
            if shutil.disk_usage(stage).free < 1_000_000_000:
                raise RuntimeError("Insufficient download disk reserve")
            lower = datetime.combine(a,time.min,timezone.utc)
            upper = datetime.combine(b+timedelta(days=1),time.min,timezone.utc)
            result = dl.download_series(code, tf=timeframe, start=lower, end=upper, side=side)
            if not result.ok or result.not_yet_published:
                raise RuntimeError("Incomplete download: "+result.summary())
            if sum(p.stat().st_size for p in Path(stage).rglob("*") if p.is_file()) > 1_000_000_000:
                raise RuntimeError("Download staging budget exceeded")
            df = load(stage, code, timeframe, start=lower, end=upper, side=side)
            if df.empty:
                continue
            ts = pd.to_datetime(df["time"], utc=True).dt.as_unit("s").astype("int64").to_numpy()
            mask = (ts >= int(lower.timestamp())) & (ts < int(upper.timestamp()))
            part = pa.table({"timestamp": ts[mask], **{
                name: df[name].to_numpy()[mask] for name in FIELDS[1:]}})
            if len(part):
                parts.append(part)
        if not parts:
            raise ValueError("No candles returned")
        table = pa.concat_tables(parts).sort_by("timestamp")
        meta = validate_candles(table)
        gaps = np.diff(table["timestamp"].to_numpy())
        if missing or not any(r[0] == key for r in cache.catalog()):
            cache.put(key, table)
        return {"key": key, **meta, "gap_count": int(np.count_nonzero(gaps > seconds)),
                "irregular_intervals": int(np.count_nonzero(gaps % seconds)),
                "source": "dukascopy", "side": side, "timezone": "UTC",
                "cache_hit": not missing, "reused_candles": reused,
                "download_ranges": [[a.isoformat(),b.isoformat()] for a,b in missing]}

def slice_dates(table, first, last):
    lo = int(datetime.combine(first,time.min,timezone.utc).timestamp())
    hi = int(datetime.combine(last+timedelta(days=1),time.min,timezone.utc).timestamp())
    ts = table["timestamp"]
    return table.filter(pc.and_(pc.greater_equal(ts,lo),pc.less(ts,hi)))
