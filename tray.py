"""Notification area for the Windows process that owns the board port."""
import ctypes as ct
import threading
import time
from ctypes import wintypes as w
from pathlib import Path

RESTART = 75
OPEN, RELOAD, EXIT = 1, 2, 3
WM_TRAY, WM_TIMER, WM_CLOSE = 0x8001, 0x113, 0x10
WM_STATUS = WM_TRAY + 1
WM_LBUTTONDBLCLK, WM_CONTEXTMENU, NIN_KEYSELECT = 0x203, 0x7B, 0x401
CLASS_NAME = "DeciLatch.Tray"
STRINGS = {
    "zh": ("打开看板(&O)", "重启看板(&R)", "退出(&X)", "全部项目", "进行中 {} · 待验收 {}",
           "上次同步", "同步异常", "正在同步…", "运行中"),
    "ja": ("ボードを開く(&O)", "再起動(&R)", "終了(&X)", "すべてのプロジェクト", "進行中 {} · レビュー待ち {}",
           "最終同期", "同期エラー", "同期中…", "実行中"),
    "en": ("&Open board", "&Restart board", "E&xit", "All projects", "In progress {} · In review {}",
           "Last sync", "Sync error", "Syncing…", "Running"),
}
labels = STRINGS["zh"]
language_changed = threading.Event()


def set_language(lang):
    global labels
    labels = STRINGS[lang]
    language_changed.set()


user = ct.WinDLL("user32", use_last_error=True)
shell = ct.WinDLL("shell32", use_last_error=True)
kernel = ct.WinDLL("kernel32", use_last_error=True)
WndProc = ct.WINFUNCTYPE(w.LPARAM, w.HWND, w.UINT, w.WPARAM, w.LPARAM)


class WindowClass(ct.Structure):
    _fields_ = [
        ("style", w.UINT), ("proc", WndProc), ("classExtra", ct.c_int), ("windowExtra", ct.c_int),
        ("instance", w.HINSTANCE), ("icon", w.HICON), ("cursor", w.HANDLE), ("brush", w.HBRUSH),
        ("menu", w.LPCWSTR), ("name", w.LPCWSTR),
    ]


class NotifyIcon(ct.Structure):
    _fields_ = [
        ("size", w.DWORD), ("hwnd", w.HWND), ("id", w.UINT), ("flags", w.UINT),
        ("callback", w.UINT), ("icon", w.HICON), ("tip", w.WCHAR * 128),
        ("state", w.DWORD), ("mask", w.DWORD), ("info", w.WCHAR * 256), ("version", w.UINT),
        ("title", w.WCHAR * 64), ("infoFlags", w.DWORD), ("guid", w.BYTE * 16), ("balloon", w.HICON),
    ]


kernel.GetModuleHandleW.restype = w.HINSTANCE
user.CreateWindowExW.restype = w.HWND
user.LoadImageW.restype = w.HICON
user.CreatePopupMenu.restype = w.HMENU
user.DefWindowProcW.restype = w.LPARAM
user.DefWindowProcW.argtypes = WndProc._argtypes_


def popup(hwnd):
    menu = w.HMENU(user.CreatePopupMenu())
    try:
        user.AppendMenuW(menu, 0, OPEN, labels[0])
        user.SetMenuDefaultItem(menu, OPEN, False)
        user.AppendMenuW(menu, 0x800, 0, None)  # MF_SEPARATOR
        user.AppendMenuW(menu, 0, RELOAD, labels[1])
        user.AppendMenuW(menu, 0, EXIT, labels[2])
        point = w.POINT()
        user.GetCursorPos(ct.byref(point))
        user.SetForegroundWindow(hwnd)
        # Return the selected command and allow right-click selection.
        return user.TrackPopupMenu(menu, 0x102, point.x, point.y, 0, hwnd, None)
    finally:
        user.PostMessageW(hwnd, 0, 0, 0)
        user.DestroyMenu(menu)


def counts(cards, live):
    """Mirror board.js unifiedLane for the unfiltered, all-project board."""
    items = {c["id"]: c for c in cards if c["scope"] in ("main", "agent")}
    items.update(live["native"] or {})
    items.update(live["ag"] or {})
    external = live["external"]
    for sid, card in external.items():
        if sid.startswith(("dispatch:", "ext:")):
            items[sid] = {"state": card.get("status")}
    doing = waiting = 0
    hidden = set(live.get("hidden", ()))
    for sid, card in items.items():
        if sid in hidden or external.get(sid, {}).get("pending"):
            continue
        key = card.get("state")
        tid = card.get("codexThread")
        if tid:
            status = live["work"].get(tid, {}).get("status")
            result = live["scenes"].get(tid, {}).get("result")
            if status == "inProgress":
                key = "doing"
            elif card["scope"] in ("codex", "exec") and card.get("archived"):
                continue
            elif status in ("new", "failed", "interrupted", "stale") or not result or result == "返工":
                continue
            else:
                key = "done" if result == "PASS" else "waiting"
        task = live["tasks"].get(sid)
        if key in ("doing", "进行中"):
            doing += 1
        elif task and task.get("done"):
            continue
        elif key == "待验收" or (key == "waiting" and tid) or (key == "done" and task):
            waiting += 1
    return doing, waiting


def sync_tip(api, previous):
    template, synced, error = labels[4:7]
    try:
        live = api("/live", {"project": ""})
        doing, waiting = counts(api("/cards", {})["cards"], live)
        summary = template.format(doing, waiting)
        if not live["warnings"]:
            return summary + "\n" + synced + time.strftime(" %m-%d %H:%M:%S"), True
    except Exception:
        # A busy or unavailable index must not disable the tray menu.
        summary = template.format("—", "—")
    return (previous or summary + "\n" + synced + " —") + " · " + error, False


def run(open_board, api=None):
    created = user.RegisterWindowMessageW("TaskbarCreated")
    notify = shell.Shell_NotifyIconW
    data = NotifyIcon(size=ct.sizeof(NotifyIcon), id=1, flags=0x87, callback=WM_TRAY,
                      tip="DeciLatch · " + labels[7 if api else 8], version=4)
    stopped = threading.Event()
    status_text = ""

    def refresh():
        nonlocal status_text
        last = ""
        while not stopped.is_set():
            if language_changed.is_set():
                language_changed.clear()
                last = ""
            status_text, success = sync_tip(api, last)
            if success:
                last = status_text
            if not stopped.is_set():
                user.PostMessageW(hwnd, WM_STATUS, 0, 0)
            language_changed.wait(30)

    def register():
        if notify(0, ct.byref(data)):  # NIM_ADD
            notify(4, ct.byref(data))  # NIM_SETVERSION
            user.KillTimer(hwnd, 1)
        else:
            user.SetTimer(hwnd, 1, 3000, None)  # Explorer may still be starting.

    @WndProc
    def handle(window, msg, wp, lp):
        if msg == WM_TRAY:
            event = lp & 0xffff
            command = popup(hwnd) if event == WM_CONTEXTMENU else 0
            if event in (WM_LBUTTONDBLCLK, NIN_KEYSELECT) or command == OPEN:
                open_board()
            elif command in (RELOAD, EXIT):
                user.PostQuitMessage(RESTART if command == RELOAD else 0)
        elif msg == WM_STATUS:
            data.tip = "DeciLatch · " + labels[3] + "\n" + status_text
            notify(1, ct.byref(data))  # NIM_MODIFY
        elif msg == created or msg == WM_TIMER:
            register()
        elif msg == WM_CLOSE:
            user.PostQuitMessage(0)
        else:
            return user.DefWindowProcW(window, msg, wp, lp)
        return 0

    instance = w.HINSTANCE(kernel.GetModuleHandleW(None))
    cls = WindowClass(proc=handle, instance=instance, name=CLASS_NAME)
    if not user.RegisterClassW(ct.byref(cls)):
        raise ct.WinError(ct.get_last_error())
    hwnd = w.HWND(user.CreateWindowExW(0, CLASS_NAME, "DeciLatch", 0, 0, 0, 0, 0, None, None, instance, None))
    try:
        if not hwnd:
            raise ct.WinError(ct.get_last_error())
        data.hwnd = hwnd
        size = user.GetSystemMetrics(49)  # SM_CXSMICON
        data.icon = user.LoadImageW(None, str(Path(__file__).with_name("icons") / "kanban.ico"), 1, size, size, 0x10)
        if not data.icon:
            raise ct.WinError(ct.get_last_error())
        register()
        if api:
            threading.Thread(target=refresh, daemon=True).start()
        msg = w.MSG()
        while (status := user.GetMessageW(ct.byref(msg), None, 0, 0)) > 0:
            user.TranslateMessage(ct.byref(msg))
            user.DispatchMessageW(ct.byref(msg))
        if status == -1:
            raise ct.WinError(ct.get_last_error())
        return msg.wParam
    finally:
        stopped.set()
        language_changed.set()
        notify(2, ct.byref(data))  # NIM_DELETE
        user.DestroyWindow(hwnd)
        user.DestroyIcon(w.HICON(data.icon))
        user.UnregisterClassW(CLASS_NAME, instance)
