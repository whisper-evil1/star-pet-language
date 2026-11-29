# -*- coding: utf-8 -*-
"""真机 GUI 冒烟：用真实 Tk 窗口跑一遍 PetApp，验证「窗口起来 / 静置完全静止 / 多帧动作在推进 / 气泡能弹」。

和 selftest.py 的分工：selftest 是无 GUI 的逻辑自检（构造假窗口算几何），
本脚本会真的开一个透明窗口、跑真实事件循环，跑完自己关掉，耗时约 3 秒。

用法（需要桌面会话，不能用 pythonw）：
    python tools/gui_smoke.py
    python tools/gui_smoke.py --json        # 只输出 JSON，便于管道处理

退出码：0 = 全过；1 = 有项失败；2 = 起不来（异常或不带 tkinter）
"""
import argparse
import json
import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

try:
    import tkinter as tk
except ImportError:
    print("当前解释器不带 tkinter，换一个官方 Python 再跑（安装时勾 tcl/tk）")
    sys.exit(2)

import pet_app  # noqa: E402

HOLDER = {}
REPORT = {"ok": False}


def _patch():
    """不改产品代码：只包一层 __init__ 拿到实例，包一层 mainloop 在真循环里采样。"""
    orig_init = pet_app.PetApp.__init__

    def init(self):
        HOLDER["app"] = self
        orig_init(self)

    pet_app.PetApp.__init__ = init


def _run(settle_ms=900, gap_ms=40, n_idle=13, n_fly=26):
    orig_mainloop = tk.Tk.mainloop
    idle, fly = [], []

    def mainloop(self, n=0):
        app = HOLDER["app"]

        def snap():
            info = app.label.place_info()
            return {
                "x": int(float(info.get("x", 0) or 0)),
                "y": int(float(info.get("y", 0) or 0)),
                "state": app.state,
                "frame": app.frame,
            }

        def phase1(i=0):
            idle.append(snap())
            if i + 1 < n_idle:
                self.after(gap_ms, lambda: phase1(i + 1))
            else:
                self.after(80, phase2_start)

        def phase2_start():
            app._set_state("fly")          # 4 帧 / 10fps，用来验证帧动画真的推进
            phase2(0)

        def phase2(i=0):
            fly.append(snap())
            if i + 1 < n_fly:
                self.after(gap_ms, lambda: phase2(i + 1))
            else:
                phase3()

        def phase3():
            app._show_bubble("冒烟测试：今天也要好好休息呀", small=True)
            self.after(420, finish)

        def finish():
            try:
                bub = app.bub
                bub_state = {"exists": bool(bub.winfo_exists()),
                             "mapped": bool(bub.winfo_ismapped()),
                             "geometry": bub.winfo_geometry()}
            except Exception as e:  # noqa: BLE001
                bub_state = {"exists": False, "mapped": False, "geometry": repr(e)}

            def stat(rows):
                xs = [r["x"] for r in rows]
                ys = [r["y"] for r in rows]
                steps = [max(abs(rows[i]["x"] - rows[i - 1]["x"]),
                             abs(rows[i]["y"] - rows[i - 1]["y"]))
                         for i in range(1, len(rows))]
                return {
                    "samples": len(rows),
                    "moved": sum(1 for r in rows if r["x"] or r["y"]),
                    "max_step": max(steps) if steps else 0,
                    "dx": [min(xs), max(xs)],
                    "dy": [min(ys), max(ys)],
                    "states": sorted({r["state"] for r in rows}),
                    "frames": sorted({r["frame"] for r in rows}),
                }

            REPORT.update({
                "ok": True,
                "window": {
                    "mapped": bool(self.winfo_ismapped()),
                    "viewable": bool(self.winfo_viewable()),
                    "geometry": self.winfo_geometry(),
                    "size": [self.winfo_width(), self.winfo_height()],
                },
                "pet": {"id": app.pet_id, "name": app.pet_name},
                "idle": stat(idle),
                "fly": stat(fly),
                "bubble": bub_state,
                "tk_error_log": os.path.exists(os.path.join(ROOT, "_raw", "tk_error.txt")),
            })
            self.quit()
            try:
                self.destroy()
            except Exception:
                pass

        self.after(settle_ms, phase1)
        orig_mainloop(self, n)

    tk.Tk.mainloop = mainloop


def _judge(r):
    """返回 [(项, 通过?, 实测值)]。idle 单帧是设计如此（stills:true），不算失败。"""
    w = r.get("window", {})
    i = r.get("idle", {})
    f = r.get("fly", {})
    b = r.get("bubble", {})
    return [
        ("窗口真实映射", w.get("mapped") and w.get("viewable"), w.get("geometry")),
        ("窗口尺寸合理", (w.get("size") or [0])[0] >= 120, w.get("size")),
        ("静置完全静止（无位移）", i.get("max_step", 99) == 0 and i.get("moved") == 0,
         "max_step=%s moved=%s dx=%s dy=%s"
         % (i.get("max_step"), i.get("moved"), i.get("dx"), i.get("dy"))),
        ("动作切换生效", f.get("states") == ["fly"], f.get("states")),
        ("多帧动画在推进", len(f.get("frames") or []) > 1, f.get("frames")),
        ("气泡窗口弹出", b.get("mapped"), b.get("geometry")),
        ("无 Tk 回调异常", not r.get("tk_error_log"),
         "有 _raw/tk_error.txt" if r.get("tk_error_log") else "日志未生成"),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="只输出 JSON")
    args = ap.parse_args()

    _patch()
    try:
        _run()
        pet_app.PetApp()
    except Exception:
        REPORT["error"] = traceback.format_exc()

    if not REPORT.get("ok"):
        print(REPORT.get("error") or "窗口没起来（是否没有桌面会话？）")
        return 2

    rows = _judge(REPORT)
    passed = sum(1 for _, ok, _ in rows if ok)
    REPORT["checks"] = [{"item": k, "pass": bool(v), "detail": str(d)} for k, v, d in rows]
    REPORT["summary"] = "%d/%d" % (passed, len(rows))

    if args.json:
        print(json.dumps(REPORT, ensure_ascii=False, indent=1))
    else:
        for k, ok, d in rows:
            print("[%s] %-12s %s" % ("PASS" if ok else "FAIL", k, d))
        print("\nGUI SMOKE  %s  (%s)"
              % ("PASS" if passed == len(rows) else "FAIL", REPORT["summary"]))
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
