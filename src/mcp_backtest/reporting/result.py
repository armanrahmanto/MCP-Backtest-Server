"""Assemble opt-in reporting while reserving space for the MCP job envelope."""
from json import dumps
from operator import index
from .statistics import standard_statistics

# JobStore payload cap 256 KiB; leave additional headroom for job metadata.
MAX_RESULT_BYTES = 750 * 1024


def _size(value):
    return len(dumps(value,allow_nan=False).encode("utf-8"))+1


def reporting_result(broker, *, extra=None, max_bytes=MAX_RESULT_BYTES):
    """Return legacy summary plus versioned reporting; omit detail before aggregates."""
    max_bytes=index(max_bytes)
    if not 0<max_bytes<=MAX_RESULT_BYTES:
        raise ValueError("Invalid reporting result budget")
    result=broker.summary()
    if extra is not None:
        if "reporting" in extra or result.keys() & extra.keys():
            raise ValueError("Extra result keys collide with broker summary")
        result.update(extra)
    r=dict(schema_version=1,statistics=standard_statistics(broker.closed,broker.initial_balance))
    result["reporting"]=r
    if broker.trade_recorder is not None:
        r["trades"]=broker.trade_recorder.report()
    if broker.account_reporter is not None:
        r.update(broker.account_reporter.report(result))
    if _size(result)<=max_bytes:
        return result

    # Drop optional detail deterministically; never change an aggregate.
    if "trades" in r:
        t=r["trades"]
        for key in ("events","details"):
            if t[key]:
                t[key]=[]
                t[key+"_truncated"]=True
                if _size(result)<=max_bytes:
                    return result
    if "curves" in r:
        curve=r["curves"]
        pinned=set(curve["pinned"].values())
        points=[p for p in curve["points"] if p[0] in pinned]
        curve.update(points=points,returned=len(points),truncated=len(points)<curve["observations"],
                     risk_events_omitted=curve["risk_events"]-sum(p[-2] or p[-1] for p in points))
        curve["budget_pins_only"]=True
        if _size(result)<=max_bytes:
            return result
    raise ValueError("Reporting aggregates exceed result budget")
