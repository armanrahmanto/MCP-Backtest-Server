"""Local MCP API; worker exclusively owns candle cache writes."""
import sqlite3
from pathlib import Path
from typing import Annotated
from pydantic import Field
from mcp.server.fastmcp import FastMCP
from mcp_backtest.jobs.store import JobStore
from mcp_backtest.research.registry import AlgorithmRegistry
from mcp_backtest.jobs.limits import DEFAULT_TIMEOUT, MIN_TIMEOUT, MAX_TIMEOUT, validate_timeout

BASE = Path("/var/lib/mcp-backtest")
mcp = FastMCP("MCP Backtest Server",host="127.0.0.1",port=8767,
              stateless_http=True,json_response=True)

def store():
    return JobStore(BASE/"jobs.sqlite")

@mcp.tool()
def server_status() -> dict:
    """Return local queue status and research limits."""
    with store().connection() as db:
        counts = dict(db.execute("SELECT status,count(*) FROM jobs GROUP BY status").fetchall())
    return {"jobs":counts,"max_candles":1000000,"default_candles":500000,
            "max_history_years":10,"workers":1,"live_trading":False,
            "default_timeout_seconds":DEFAULT_TIMEOUT,"min_timeout_seconds":MIN_TIMEOUT,
            "max_timeout_seconds":MAX_TIMEOUT}

@mcp.tool()
def data_catalog() -> list[dict]:
    """List cached candle datasets without modifying cache."""
    path = BASE/"cache/catalog.sqlite"
    if not path.exists():
        return []
    db = sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    db.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in db.execute("SELECT key,bytes,candles,start,end FROM datasets ORDER BY accessed DESC")]
    finally:
        db.close()

@mcp.tool()
def data_fetch(symbol:str,timeframe:str,start:str,end:str,side:str="BID") -> dict:
    """Queue historical candle download; dates are inclusive ISO dates."""
    id_ = store().submit("data_fetch",dict(symbol=symbol,timeframe=timeframe,start=start,end=end,side=side))
    return {"job_id":id_,"status":"queued"}

@mcp.tool()
def research_run(dataset:str,source:str,params:dict|None=None,algorithm:str="dynamic",category:str="uncategorized",version:str="1",
                 timeout_seconds:Annotated[int, Field(strict=True, ge=MIN_TIMEOUT, le=MAX_TIMEOUT)]=DEFAULT_TIMEOUT) -> dict:
    """Queue Python research with a bounded per-job execution timeout in seconds."""
    timeout_seconds = validate_timeout(timeout_seconds)
    if not source.strip() or len(source.encode())>65536:
        raise ValueError("Source must contain 1–65536 bytes")
    if not any(r["key"]==dataset for r in data_catalog()):
        raise ValueError("Unknown cached dataset")
    if any(not x.strip() or len(x)>128 for x in (algorithm,category,version)):
        raise ValueError("Invalid algorithm metadata")
    id_ = store().submit("research",dict(dataset=dataset,execution_mode="dynamic",algorithm=algorithm,category=category,version=version,source=source,params=params or {},timeout_seconds=timeout_seconds))
    return {"job_id":id_,"status":"queued","timeout_seconds":timeout_seconds}

@mcp.tool()
def job_status(job_id:str) -> dict:
    """Read job state; progress is coarse, not a measured ETA."""
    j = store().get(job_id)
    status = {k:v for k,v in j.items() if k not in ("payload","result")}
    if j["kind"] == "research":
        status["timeout_seconds"] = j["payload"].get("timeout_seconds", DEFAULT_TIMEOUT)
    return status

@mcp.tool()
def job_cancel(job_id:str) -> dict:
    """Request cancellation; active downloads may finish before cancellation takes effect."""
    j = store().cancel(job_id)
    return {"job_id":job_id,"status":j["status"],"cancel_requested":bool(j["cancel_requested"])}

@mcp.tool()
def result_get(job_id:str) -> dict:
    """Retrieve persistent result, parameters and submitted source."""
    return store().get(job_id)

@mcp.tool()
def research_list(dataset:str|None=None,limit:int=20,offset:int=0,category:str|None=None,algorithm:str|None=None) -> list[dict]:
    """List persistent research jobs; use result_get for full source and results."""
    return store().research_list(dataset,limit,offset,category,algorithm)

@mcp.tool()
def algorithm_register(category:str, algorithm:str, version:str, source:str) -> dict:
    """Register immutable reusable Python source; registration does not execute or validate strategy behavior."""
    return AlgorithmRegistry(store()).register(category,algorithm,version,source)

@mcp.tool()
def algorithm_list(category:str|None=None, algorithm:str|None=None, limit:int=20, offset:int=0) -> list[dict]:
    """List registered algorithm versions without source."""
    return AlgorithmRegistry(store()).list(category,algorithm,limit,offset)

@mcp.tool()
def algorithm_get(category:str, algorithm:str, version:str) -> dict:
    """Retrieve exact registered source and verified SHA-256."""
    return AlgorithmRegistry(store()).get(category,algorithm,version)

@mcp.tool()
def research_run_registered(dataset:str, category:str, algorithm:str, version:str, params:dict|None=None,
                            timeout_seconds:Annotated[int, Field(strict=True, ge=MIN_TIMEOUT, le=MAX_TIMEOUT)]=DEFAULT_TIMEOUT) -> dict:
    """Queue an exact registered version using the existing isolated research execution path."""
    entry = AlgorithmRegistry(store()).get(category,algorithm,version)
    return research_run(dataset=dataset,source=entry["source"],params=params,algorithm=algorithm,
                        category=category,version=version,timeout_seconds=timeout_seconds)

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
