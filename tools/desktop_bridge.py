# -*- coding: utf-8 -*-
"""本地桌面桥：给网页主界面一个「去桌面」入口。

只监听 127.0.0.1，不对外网开放；做两件事：
1. 确保桌宠进程在跑（读 runtime.pid，失效就重新拉起 pet_app.py）；
2. 最小化其它窗口，露出桌面，让桌宠直接可见。

网页端从 file:// 或 http:// 都能 fetch（带 CORS 头）。
命令行：
    python tools/desktop_bridge.py              # 常驻服务（启动器在后台拉起）
    python tools/desktop_bridge.py --once       # 只执行一次「去桌面」并退出
    python tools/desktop_bridge.py --status     # 查询状态
"""
import ctypes
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PID_FILE = os.path.join(ROOT, "runtime.pid")
PORT = 8766

SW_MINIMIZE = 6
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
STILL_ACTIVE = 259

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = wintypes.LONG
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


def _alive(pid):
    """进程还在跑吗（不依赖 psutil / wmic）。"""
    if not pid or pid <= 0:
        return False
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return False
    try:
        code = wintypes.DWORD()
        if not kernel32.GetExitCodeProcess(h, ctypes.byref(code)):
            return False
        return code.value == STILL_ACTIVE
    finally:
        kernel32.CloseHandle(h)


def _read_pid():
    try:
        with open(PID_FILE, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except Exception:
        return 0


def _pythonw():
    """优先用已验证带 tkinter 的解释器；找不到再退回 PATH。"""
    candidates = [
        r"C:\programs\MSYS2\ucrt64\bin\pythonw.exe",
        os.path.join(ROOT, "pythonw.exe"),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return "pythonw.exe"


def ensure_pet():
    """确保桌宠在桌面，返回 (pid, 是否本次新启动)。"""
    pid = _read_pid()
    if _alive(pid):
        return pid, False
    flags = 0
    if hasattr(subprocess, "CREATE_NO_WINDOW"):
        flags = subprocess.CREATE_NO_WINDOW
    proc = subprocess.Popen(
        [_pythonw(), os.path.join(ROOT, "pet_app.py")],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=flags, close_fds=True,
    )
    for _ in range(30):
        if _alive(proc.pid):
            return proc.pid, True
        time.sleep(0.1)
    return proc.pid, False


def _pet_pids():
    """桌宠主窗口与气泡/泡泡都是标题为 tk 的小窗，统一排除，别把自己最小化掉。"""
    pids = set()
    pid = _read_pid()
    if _alive(pid):
        pids.add(pid)

    def cb(hwnd, _):
        try:
            if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                return True
            if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
                return True
            n = user32.GetWindowTextLengthW(hwnd)
            if n != 2:
                return True
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value != "tk":
                return True
            r = wintypes.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            if (r.right - r.left) <= 420 and (r.bottom - r.top) <= 420:
                wp = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wp))
                pids.add(wp.value)
        except Exception:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return pids


def minimize_others():
    """最小化除桌宠外的可见窗口，露出桌面。返回被最小化的窗口数。"""
    keep = _pet_pids()
    count = [0]

    def cb(hwnd, _):
        try:
            if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                return True
            if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
                return True
            wp = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wp))
            if wp.value in keep:
                return True
            n = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            if buf.value == "Program Manager":
                return True
            user32.ShowWindow(hwnd, SW_MINIMIZE)
            count[0] += 1
        except Exception:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return count[0]


def show_desktop():
    pid, started = ensure_pet()
    n = minimize_others()
    return {"ok": True, "pet_pid": pid, "pet_started": started, "minimized": n}


class Handler(BaseHTTPRequestHandler):
    server_version = "XingchongyuBridge/1.0"

    def _send(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send({"ok": True})

    def do_GET(self):
        if self.path.startswith("/api/status"):
            pid = _read_pid()
            self._send({"ok": True, "pet_pid": pid, "pet_running": _alive(pid),
                        "bridge": "up"})
        else:
            self._send({"ok": False, "error": "not found"}, 404)

    def do_POST(self):
        if self.path.startswith("/api/show-desktop") or self.path.startswith("/api/launch-pet"):
            try:
                self._send(show_desktop())
            except Exception as exc:  # noqa: BLE001
                self._send({"ok": False, "error": repr(exc)}, 500)
        else:
            self._send({"ok": False, "error": "not found"}, 404)

    def log_message(self, fmt, *args):
        pass  # 后台服务不写控制台，避免 pythonw 抛错


def _out(obj):
    if sys.stdout:  # pythonw 下 stdout 是 None，不能无条件 print
        print(json.dumps(obj, ensure_ascii=False))


def main():
    if "--once" in sys.argv:
        _out(show_desktop())
        return 0
    if "--status" in sys.argv:
        pid = _read_pid()
        _out({"pet_pid": pid, "pet_running": _alive(pid)})
        return 0
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    srv.daemon_threads = True
    srv.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
