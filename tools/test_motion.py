# -*- coding: utf-8 -*-
"""静止确定性单测：锁住「宠物在桌面上完全不动、帧间隔恒定」。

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
    check("静置落点恒为原点", all(p == (0.0, 0.0) for p in rows),
          "unique=%s" % sorted(set(rows)))

    hot = sample(excite_t=1000.0, seconds=3.0)
    check("状态切换也不产生位移", all(p == (0.0, 0.0) for p in hot),
          "unique=%s" % sorted(set(hot)))

    walk = sample(state="walk")
    check("走路状态同样静止", all(p == (0.0, 0.0) for p in walk),
          "unique=%s" % sorted(set(walk)))

    base = 1.0 / 6.0
    iv = [pet_app.frame_interval(6, 2000.0 + i * 0.25, 12.3) for i in range(241)]
    check("帧间隔恒定无起伏", all(abs(v - base) < 1e-12 for v in iv),
          "unique=%s base=%.4f" % (sorted(set(iv)), base))

    print("\n%d checks, %d failed" % (4, len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
