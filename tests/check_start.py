"""Exercise Windows launch and recovery without touching the active board."""
import os
import runpy
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from tray import RESTART

with TemporaryDirectory() as temp, patch.dict(os.environ, AI_KANBAN_DATA=temp):
    start = runpy.run_path(str(root / "launch.pyw"))["launch"]
    log = Path(temp) / "startup.log"
    with patch.object(sys, "argv", ["launch.pyw", "--quiet"]), patch("subprocess.call", return_value=0) as run:
        start()
        run.assert_called_once_with([sys.executable, "-B", str(root / "board.py"), "--tray", "--quiet"], cwd=root)
        assert not log.exists()
    with patch.object(sys, "argv", ["launch.pyw"]), patch("subprocess.call", side_effect=[RESTART, 0]) as run, \
            patch("time.sleep") as sleep:
        start()
        assert run.call_count == 2 and "--quiet" in run.call_args.args[0]
        sleep.assert_not_called()
        assert not log.exists()
    with patch.object(sys, "argv", ["launch.pyw"]), patch("subprocess.call", side_effect=[1, 0]) as run, \
            patch("time.sleep") as sleep:
        start()
        assert "--quiet" not in run.call_args_list[0].args[0] and "--quiet" in run.call_args.args[0]
        sleep.assert_called_once_with(2)
        assert "exit 1 failures 1" in log.read_text(encoding="utf8")
    with patch("subprocess.call", return_value=2) as run, patch("time.sleep"):
        try:
            start()
        except SystemExit as exit_code:
            assert exit_code.code == 2 and run.call_count == 4
        else:
            raise AssertionError("retry limit ignored")
print("OK: silent startup, single browser launch, duplicate exit, retry limit and local exit log")
