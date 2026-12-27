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

with TemporaryDirectory() as temp, patch.dict(os.environ, DECILATCH_DATA=temp, AI_KANBAN_DATA=temp + "-old"):
    (Path(temp) / "config.json").write_bytes((root / "config.example.json").read_bytes())
    launcher = runpy.run_path(str(root / "launch.pyw"))
    start = launcher["launch"]
    import archive
    assert launcher["DATA"] == archive.DATA == Path(temp)
    assert archive.DB == Path(temp) / "archive.sqlite3"
    with patch.dict(os.environ, DECILATCH_DATA="", AI_KANBAN_DATA=temp):
        assert archive.data_directory() == Path(temp)
    with patch.dict(os.environ, DECILATCH_DATA="", AI_KANBAN_DATA=""):
        drive = Path(temp) / "drive"
        project = drive / "repos" / "DeciLatch"
        local = project / ".local" / "data"
        current, legacy = drive / "DeciLatch-Data", drive / "AI-Kanban-Data"
        assert archive.data_directory(drive, project) == local
        assert not drive.exists()
        legacy.mkdir(parents=True)
        (legacy / "config.json").write_text("{}", encoding="utf8")
        assert archive.data_directory(drive, project) == legacy
        old_db = legacy / "archive.sqlite3"
        old_db.write_bytes(b"existing archive")
        current.mkdir()
        (current / "config.json").write_text("{}", encoding="utf8")
        assert archive.data_directory(drive, project) == legacy
        (current / "archive.sqlite3").touch()
        assert archive.data_directory(drive, project) == legacy
        (current / "archive.sqlite3").write_bytes(b"migrated archive")
        local.mkdir(parents=True)
        (local / "config.json").write_text("{}", encoding="utf8")
        (local / "archive.sqlite3").touch()
        assert archive.data_directory(drive, project) == current
        (local / "archive.sqlite3").write_bytes(b"local archive")
        assert archive.data_directory(drive, project) == local
        with patch.dict(os.environ, DECILATCH_DATA=temp):
            assert archive.data_directory(drive, project) == Path(temp)
        assert old_db.read_bytes() == b"existing archive"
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
print("OK: DeciLatch and legacy data paths, silent startup, single browser launch, duplicate exit, retry limit and local exit log")
