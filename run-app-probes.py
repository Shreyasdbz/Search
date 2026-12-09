"""Run Search's installed-app probes; separate log files per probe."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import sys

log_dir = Path(sys.argv[1])
log_dir.mkdir(exist_ok=True)
names = sys.argv[2:]


def run(name):
    log = log_dir / f"{name}.log"
    with log.open("w") as out:
        try:
            code = subprocess.run(["python3", f"Tests/{name}.py"], stdout=out,
                                  stderr=subprocess.STDOUT, timeout=240).returncode
        except subprocess.TimeoutExpired:
            code = 124
    text = log.read_text()
    checks = re.findall(r"^(\d+) passed, (\d+) failed", text, re.M)
    print(f"{name}: exit={code}, " + (" / ".join(checks[-1]) if checks else "see output"), flush=True)
    return code


with ThreadPoolExecutor(max_workers=3) as pool:
    sys.exit(int(any(list(pool.map(run, names)))))
