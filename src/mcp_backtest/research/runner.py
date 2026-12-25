"""Internal research subprocess entry point. No dynamic code execution."""
import json
import sys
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
    request = json.load(sys.stdin)
    print(json.dumps(run(request["path"],request["algorithm"],request["params"]),allow_nan=False))
