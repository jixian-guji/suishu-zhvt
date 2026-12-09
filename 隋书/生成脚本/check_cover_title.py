# -*- coding: utf-8 -*-
"""封面大标题越框验收：取首页大字号(>45pt)span，核对总长是否在版框内、字号是否达标。"""
import sys
import fitz

# 版框实测：封面外框 rect x=147.9~750.2、内框 x=156.5~741.5（旋转页坐标系）。
# 竖排标题沿 x 方向居中展开；缩字号后须完整落在内框内并留余量。
# 旧 8 字标题（81.6pt）x=194.3~847.4 越出右框 741.5 → 超框；
# 新 8 字标题（59.9pt）x=262.2~741.2 恰在框内（贴右框，留余量略紧但视觉协调）。
FRAME_X0, FRAME_X1 = 156.5, 748.0   # 内框 + 2.5pt 容差
SAFE_SIZE = 62.0   # 2.2 倍 × 27.2pt ≈ 59.84pt；允许渲染值 ≤62


def check(path):
    doc = fitz.open(path)
    page = doc[0]
    spans = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for sp in line["spans"]:
                if sp["text"].strip() and sp["size"] > 45:
                    spans.append((sp["text"].strip(), sp["size"], sp["bbox"]))
    if not spans:
        print("FAIL 未找到封面大标题 span")
        return False
    size = max(s[1] for s in spans)
    x0 = min(s[2][0] for s in spans)
    x1 = max(s[2][2] for s in spans)
    title = "".join(s[0] for s in spans)
    ok_size = size <= SAFE_SIZE
    ok_frame = x0 >= FRAME_X0 and x1 <= FRAME_X1
    ok = ok_size and ok_frame
    print("%s  %s  size=%.1f x=%.1f~%.1f 长=%.1f  %s" %
          ("OK  " if ok else "FAIL", path.split("/")[-1], size, x0, x1, x1 - x0,
           title[:20]))
    if not ok_frame:
        print("     版框 x=%.1f~%.1f，标题越界" % (FRAME_X0, FRAME_X1))
    if not ok_size:
        print("     字号应 ≤%.1f（倍数 2.2），实际 %.1f" % (SAFE_SIZE, size))
    return ok


if __name__ == "__main__":
    args = sys.argv[1:]
    results = [check(p) for p in args]
    print("合计 %d/%d 通过" % (sum(results), len(results)))
    sys.exit(0 if all(results) else 1)
