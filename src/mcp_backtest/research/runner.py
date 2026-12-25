"""Research subprocess entry point; dynamic code requires OS sandbox."""
import json
import sys
import resource
import numpy as np
import pyarrow.parquet as pq
from mcp_backtest.compat.oscillators import osma

def run(path,algorithm,params):
    if algorithm != "osma_summary":
        raise ValueError("Unknown internal algorithm")
    table = pq.read_table(path,columns=["close"])
    x = table["close"].to_numpy()
    hist = osma(x,**params)
    valid = hist[np.isfinite(hist)]
    return {"algorithm":algorithm,"candles":len(x),"valid":len(valid),
            "minimum":float(valid.min()) if len(valid) else None,
            "maximum":float(valid.max()) if len(valid) else None}

if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_FSIZE,(1048576,1048576))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    request = json.load(sys.stdin)
    if request["algorithm"] == "dynamic":
        source = request["source"]
        if not isinstance(source,str) or len(source.encode()) > 65536:
            raise ValueError("Invalid source size")
        table = pq.read_table("/dataset.parquet",columns=["timestamp","open","high","low","close","volume"])
        data = {name:table[name].to_numpy() for name in table.column_names}
        scope = {"__name__":"research_algorithm"}
        exec(compile(source,"<research>","exec"),scope)
        result = scope["research"](data,request["params"])
        if not isinstance(result,dict):
            raise ValueError("Research must return a dictionary")
    else:
        result = run(request["path"],request["algorithm"],request["params"])
    print(json.dumps(result,allow_nan=False))
