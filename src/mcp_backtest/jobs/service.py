"""Persistent single-worker service entry point."""
import fcntl
import time
from pathlib import Path
from .store import JobStore
from .worker import Worker
from mcp_backtest.data.cache import CandleCache

def main():
    base = Path("/var/lib/mcp-backtest")
    with (base/"worker.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        store = JobStore(base/"jobs.sqlite")
        store.recover()
        cache = CandleCache(base/"cache")
        try:
            worker = Worker(store,cache,base/"tmp")
            while True:
                if not worker.once():
                    time.sleep(.5)
        finally:
            cache.close()

if __name__ == "__main__":
    main()
