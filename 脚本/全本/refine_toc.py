# -*- coding: utf-8 -*-
"""目录页码收敛：用最新 .aux 的锚点重新生成目录 tex 并单轮编译。

两轮编译后页码仍漂移时（魏书目录 27-31 条，bootstrap 未收敛），
每跑一次本脚本即用当前 aux 刷新目录一次，通常 1-2 次即稳定。
用法：python refine_toc.py [册号 ...]   不带参数则五册全跑。
"""
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
from build_quanben import BOOKS, build_book  # noqa: E402

vols = json.load(open("vols.json", encoding="utf-8"))
only = [int(x) for x in sys.argv[1:]] or [b[0] for b in BOOKS]

for book in BOOKS:
    idx, cname, rng, stem = book
    if idx not in only:
        continue
    t0 = time.time()
    build_book(book, vols)
    subprocess.run(
        ["xelatex", "-interaction=nonstopmode",
         "-cnf-line=pool_size=30000000", "-cnf-line=save_size=10000000",
         "-jobname=" + stem, stem + ".tex"],
        capture_output=True)
    log = open(os.path.join(HERE, stem + ".log"), encoding="utf-8",
               errors="replace").read()
    pages = re.search(r"Output written on .*?\((\d+) pages", log)
    miss = len(re.findall(r"Missing character", log))
    print("册%d %-4s  %4s 页  缺字 %d  用时 %.0fs"
          % (idx, cname, pages.group(1) if pages else "?", miss, time.time() - t0),
          flush=True)
print("收敛完成", flush=True)
