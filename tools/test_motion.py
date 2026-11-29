# -*- coding: utf-8 -*-
"""微动确定性单测：锁住「平滑、不抖动、不忽快忽慢」。

用法：python tools/test_motion.py
退出码：0 全过；1 有失败。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import pet_app  # noqa: E402

FAILS = []


def check(name, ok, detail):
    print(("PASS  " if ok else "FAIL  ") + name + " | " + str(detail))
    if not ok:
        FAILS.append(name)


def sample(seed=12.3, excite_t=0.0, seconds=20.0, step=0.03, state="idle"):
    t0 = 1000.0
    n = int(seconds / step)
    return [pet_app.micro_target(t0 + i * step, seed, state, excite_t) for i in range(n + 1)]


def main():
    rows = sample()
    xs = [p[0] for p in rows]
    ys = [p[1] for p in rows]
    max_step = max(max(abs(rows[i][0] - rows[i - 1][0]),
                       abs(rows[i][1] - rows[i - 1][1])) for i in range(1, len(rows)))
    check("静置位移幅度", max(max(abs(v) for v in xs), max(abs(v) for v in ys)) <= 2.2,
          "x=[%.2f, %.2f] y=[%.2f, %.2f]" % (min(xs), max(xs), min(ys), max(ys)))
    check("相邻 30ms 位移 < 0.05px（不会看成抖动）", max_step < 0.05,
          "max_step=%.4fpx" % max_step)

    hot = sample(excite_t=1000.0, seconds=3.0)
    hot_step = max(max(abs(hot[i][0] - hot[i - 1][0]),
                       abs(hot[i][1] - hot[i - 1][1])) for i in range(1, len(hot)))
    check("状态切换回弹也是缓动", hot_step < 0.8, "max_step=%.4fpx" % hot_step)

    walk = sample(state="walk")
    check("走路时微动让位给真实动作",
          max(abs(v) for p in walk for v in p) < max(abs(v) for p in rows for v in p) * 0.5,
          "walk=%.2f idle=%.2f" % (max(abs(v) for p in walk for v in p),
                                   max(abs(v) for p in rows for v in p)))

    base = 1.0 / 6.0
    iv = [pet_app.frame_interval(6, 2000.0 + i * 0.25, 12.3) for i in range(241)]
    check("帧间隔波动收在 ±6%", min(iv) >= base * 0.94 and max(iv) <= base * 1.06,
          "range=[%.4f, %.4f] base=%.4f" % (min(iv), max(iv), base))

    print("\n%d checks, %d failed" % (5, len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
