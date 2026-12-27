"""Send events only to a private test window. No browser, live tray or service changes."""
import sys
import threading
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tray


cards = [
    {"id": "linked", "scope": "main", "codexThread": "old", "state": "doing"},
    {"id": "ready", "scope": "agent", "state": "done"},
    {"id": "confirm", "scope": "main", "state": "waiting"},
    {"id": "hidden", "scope": "observer", "state": "doing"},
]
live = {
    "native": {key: {"scope": "codex", "codexThread": key, "archived": key == "archive"}
               for key in ("active", "review", "archive", "stale", "accepted")},
    "ag": {"ag-a": {"state": "doing"}, "ag-b": {"state": "desktop"}},
    "work": {"active": {"status": "inProgress"}, "stale": {"status": "stale"}},
    "scenes": {key: {"result": "待验收"} for key in ("review", "archive", "stale", "accepted")},
    "tasks": {"ready": {"done": False}, "accepted": {"done": True}},
    "external": {"dispatch:a": {"status": "进行中"}, "ext:b": {"status": "待验收"},
                 "ext:c": {"status": "进行中", "pending": True}, "linked": {"status": "进行中"}},
    "warnings": [],
}
assert tray.counts(cards, live) == (3, 3)
assert tray.counts(cards, dict(live, hidden=["active", "ready", "ag-a", "ext:b"])) == (1, 1)


def snapshot(path, body):
    assert threading.current_thread() is not threading.main_thread()
    if path == "/live":
        assert body == {"project": ""}
        return live
    assert path == "/cards"
    return {"cards": cards}


def exercise(selection, api=None):
    calls = []
    tips = []
    opened = Mock()
    user = tray.user

    def notify(action, ptr):
        icon = ptr._obj
        calls.append(action)
        if action == 4:
            assert icon.version == 4 and icon.icon
        if action == 1:
            tips.append(icon.tip)
        if action == (1 if api else 4):
            for event in (0x201, 0x202, tray.WM_LBUTTONDBLCLK, tray.WM_CONTEXTMENU,
                          tray.WM_CONTEXTMENU, tray.WM_CONTEXTMENU):
                assert user.PostMessageW(icon.hwnd, icon.callback, 0, event | icon.id << 16)
        return True

    with patch.object(tray.shell, "Shell_NotifyIconW", side_effect=notify), \
            patch.object(user, "SetForegroundWindow"), \
            patch.object(user, "TrackPopupMenu", side_effect=[0, tray.OPEN, selection]) as menu:
        result = tray.run(opened, api)
        assert menu.call_count == 3 and opened.call_count == 2
        assert calls == ([0, 4, 1, 2] if api else [0, 4, 2])
        if api:
            assert tips[0].startswith("DeciLatch · 全部项目\n进行中 3 · 待验收 3\n上次同步 ")
            assert "异常" not in tips[0]
        return result


assert exercise(tray.RELOAD) == tray.RESTART
assert exercise(tray.EXIT, snapshot) == 0
previous = "进行中 1 · 待验收 2\n上次同步 01-01 00:00:00"
for api in (Mock(side_effect=OSError), Mock(side_effect=[dict(live, warnings=["offline"]), {"cards": cards}])):
    assert tray.sync_tip(api, previous) == (previous + " · 同步异常", False)
print("OK: tray icon, background counts, last successful sync, double-click, menu, restart, exit and cleanup")
for lang, expected in [("ja", "進行中 3 · レビュー待ち 3\n最終同期 "), ("en", "In progress 3 · In review 3\nLast sync ")]:
    tray.set_language(lang)
    tip, success = tray.sync_tip(Mock(side_effect=[live, {"cards": cards}]), "")
    assert success and tip.startswith(expected) and len(tip) + len(tray.labels[3]) + 13 < 128
