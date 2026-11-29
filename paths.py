# -*- coding: utf-8 -*-
"""资源目录：源码运行时取模块所在目录，打包后取 exe 所在目录。

素材、配置、缓存都放在 exe 同级，便于查看和修改；只读包体不内嵌 89 MB 素材。
"""
import os
import sys


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))
