# -*- coding: utf-8 -*-
"""生成静态站点 dist/：把四个网页模块拷到上线目录。

用法（项目根目录）：
    py -3 tools/build_site.py

产物：
    dist/index.html          上线导航页（仓库内保留，不被覆盖）
    dist/发布说明.txt         发布步骤（仓库内保留，不被覆盖）
    dist/showcase/           宠物小屋 + 星穹展厅
    dist/house2d/            2D 小窝
    dist/room3d/             3D 小屋

隐私：不复制本地打卡数据，showcase/data/mood_log.js 固定写空占位。
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
MODULES = ("showcase", "house2d", "room3d")
SKIP_DIRS = {"__pycache__", "_raw", "node_modules", ".git"}
SKIP_FILES = {".DS_Store", "Thumbs.db", "desktop.ini", "mood_log.js"}

MOOD_PLACEHOLDER = "// 由桌宠打卡自动生成，不要手改\nwindow.MOOD_LOG = [];\n"


def _copy(src, dst):
    os.makedirs(dst, exist_ok=True)
    n = 0
    for name in sorted(os.listdir(src)):
        s = os.path.join(src, name)
        d = os.path.join(dst, name)
        if os.path.isdir(s):
            if name in SKIP_DIRS:
                continue
            n += _copy(s, d)
        else:
            if name in SKIP_FILES or name.endswith(".pyc"):
                continue
            shutil.copy2(s, d)
            n += 1
    return n


def main():
    for mod in MODULES:
        src = os.path.join(ROOT, mod)
        if not os.path.isdir(src):
            print("缺少目录：", src, file=sys.stderr)
            return 1
        count = _copy(src, os.path.join(DIST, mod))
        print("  %-10s %4d 个文件" % (mod, count))

    mood = os.path.join(DIST, "showcase", "data", "mood_log.js")
    os.makedirs(os.path.dirname(mood), exist_ok=True)
    with open(mood, "w", encoding="utf-8", newline="\n") as f:
        f.write(MOOD_PLACEHOLDER)

    for keep in ("index.html", "发布说明.txt"):
        p = os.path.join(DIST, keep)
        if not os.path.exists(p):
            print("缺少上线文件：", p, file=sys.stderr)
            return 1
    print("站点已生成：", DIST)
    return 0


if __name__ == "__main__":
    sys.exit(main())
