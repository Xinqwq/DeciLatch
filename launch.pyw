"""Keep the local board running in the signed-in Windows session."""
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from tray import RESTART

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("AI_KANBAN_DATA", Path(ROOT.anchor) / "AI-Kanban-Data"))


def launch():
    quiet = "--quiet" in sys.argv
    failures = 0
    while True:
        started = time.monotonic()
        command = [sys.executable, "-B", str(ROOT / "board.py"), "--tray"]
        if quiet:
            command.append("--quiet")
        code = subprocess.call(command, cwd=ROOT)
        if code == 0:  # User exit or another copy already serves this address.
            return
        quiet = True
        if code == RESTART:
            failures = 0
            continue
        if time.monotonic() - started >= 60:
            failures = 0
        failures += 1
        try:
            with (DATA / "startup.log").open("a", encoding="utf8") as log:
                print(datetime.now().isoformat(timespec="seconds"), "exit", code, "failures", failures, file=log)
        except OSError:
            pass
        if failures > 3:
            sys.exit(code)
        time.sleep(2 ** failures)


if __name__ == "__main__":
    launch()
