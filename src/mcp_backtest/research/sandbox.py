"""Bubblewrap command for the validated VPS layout."""
from pathlib import Path

def command(dataset):
    app = Path("/opt/mcp-backtest")
    return ["/usr/bin/bwrap","--unshare-all","--die-with-parent","--new-session",
            "--clearenv","--cap-drop","ALL",
            "--ro-bind","/usr","/usr","--symlink","usr/lib","/lib",
            "--symlink","usr/lib64","/lib64",
            "--ro-bind",str(app/"python"),str(app/"python"),
            "--ro-bind",str(app/".venv"),str(app/".venv"),
            "--ro-bind",str(app/"repo/src"),"/app",
            "--ro-bind",str(Path(dataset).resolve()),"/dataset.parquet",
            "--proc","/proc","--dev","/dev","--tmpfs","/tmp",
            "--dir","/work","--chdir","/work",
            "--setenv","PATH","/usr/bin","--setenv","PYTHONPATH","/app",
            "--setenv","PYTHONDONTWRITEBYTECODE","1",
            "--setenv","OPENBLAS_NUM_THREADS","1","--setenv","OMP_NUM_THREADS","1",
            str(app/".venv/bin/python"),"-m","mcp_backtest.research.runner"]
