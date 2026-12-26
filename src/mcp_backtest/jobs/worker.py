"""Single-owner worker; research runs in a cancellable child process."""
import json
import os
import subprocess
import time
from tempfile import TemporaryFile
from mcp_backtest.data.dukascopy import fetch_candles
from mcp_backtest.research.sandbox import command
from .limits import DEFAULT_TIMEOUT, validate_timeout

class Worker:
    def __init__(self,store,cache,tmp_dir,timeout=DEFAULT_TIMEOUT):
        self.store,self.cache,self.tmp_dir = store,cache,tmp_dir
        self.timeout = validate_timeout(timeout)

    def once(self):
        job = self.store.claim()
        if job is None:
            return False
        id_,p = job["id"],job["payload"]
        try:
            if self.store.get(id_)["cancel_requested"]:
                self.store.finish(id_)
                return True
            if job["kind"] == "data_fetch":
                result = fetch_candles(self.cache,self.tmp_dir,**p)
            else:
                result = self.research(id_,p)
            self.store.finish(id_,result)
        except Exception as exc:
            self.store.finish(id_,error=str(exc)[:2000])
        return True

    def research(self,id_,p):
        timeout = validate_timeout(p.get("timeout_seconds", self.timeout))
        mode = p.get("execution_mode", "dynamic" if p.get("source") else p.get("algorithm"))
        if mode not in ("osma_summary","dynamic"):
            raise ValueError("Unknown research algorithm")
        source = p.get("source","")
        if not isinstance(source,str) or len(source.encode()) > 65536:
            raise ValueError("Invalid source size")
        with self.cache.lease(p["dataset"]) as path, TemporaryFile(dir=self.tmp_dir) as output, TemporaryFile(dir=self.tmp_dir) as input_:
            request = json.dumps({"path":"/dataset.parquet","algorithm":mode,"params":p.get("params",{}),"source":source})
            env = {k:v for k,v in os.environ.items() if k in ("PATH","PYTHONPATH","LANG","TMPDIR")}
            env.update(OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",PYTHONDONTWRITEBYTECODE="1")
            input_.write(request.encode())
            input_.seek(0)
            start = time.monotonic()
            with subprocess.Popen(command(path),
                                  stdin=input_,stdout=output,stderr=output,env=env) as proc:
                try:
                    self.store.progress(id_,.1)
                    while proc.poll() is None:
                        if self.store.get(id_)["cancel_requested"]:
                            raise RuntimeError("Cancelled")
                        if time.monotonic()-start >= timeout:
                            raise TimeoutError("Research timeout")
                        time.sleep(.1)
                    output.seek(0)
                    raw = output.read(1048577)
                    if proc.returncode:
                        raise RuntimeError(raw.decode(errors="replace")[-2000:])
                    if len(raw)>1048576:
                        raise ValueError("Research output too large")
                    return json.loads(raw)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait()
