# -*- coding: utf-8 -*-
"""《旧唐书》底本诊断 v2：目录/正文配对、部类分布、异常字符、分册估算。"""
import re
import collections

SRC = "C:/git/daizhigev20/史藏/正史/旧唐书.txt"
CN = "〇零一二三四五六七八九十百"

TOC_RE = re.compile(r"^卷([%s]+)([上下中]?)\s+(.+)$" % CN)
# 正文标题：部类第N（可带上下）＋篇名；容忍「列伟」错字
HEAD_RE = re.compile(r"^(本纪|志|列传|列伟|列传卷)第?([%s]+)([上下中]?)\s*(\S*)\s*$" % CN)


def cn2int(s):
    d = {c: i for i, c in enumerate("〇一二三四五六七八九")}
    d["零"] = 0
    if s == "十":
        return 10
    if "百" in s:
        a, _, b = s.partition("百")
        h = (d.get(a, 0) if a else 1) * 100
        return h + cn2int(b) if b else h
    if "十" in s:
        a, _, b = s.partition("十")
        t = (d.get(a, 1) if a else 1) * 10
        return t + (d.get(b, 0) if b else 0)
    return d.get(s, 0)


def main():
    s = open(SRC, encoding="utf-8").read()
    lines = s.split("\n")

    # ---- 目录块 ----
    toc = []
    for i, l in enumerate(lines):
        m = TOC_RE.match(l.strip())
        if m:
            toc.append((i, m.group(1), m.group(2), m.group(3).strip()))
        elif toc and i > toc[-1][0] + 1:
            break
    print("=== 目录 ===")
    print("条目", len(toc), "起", toc[0][0], "止", toc[-1][0])
    print("首", toc[0][1:], "末", toc[-1][1:])
    dup = [t for t, c in collections.Counter(
        (a, b, c) for _, a, b, c in toc).items() if c > 1]
    print("重复条目", dup)

    toc_end = toc[-1][0]
    print("目录后首行", toc_end + 1, repr(lines[toc_end + 1][:40]),
          "次", toc_end + 2, repr(lines[toc_end + 2][:40]))

    # ---- 正文标题 ----
    heads = []
    for i in range(toc_end + 1, len(lines)):
        t = lines[i].strip()
        if not t or len(t) > 40:
            continue
        m = HEAD_RE.match(t)
        if m:
            heads.append((i, m.group(1), m.group(2), m.group(3), m.group(4)))
    print("\n=== 正文标题 ===")
    print("条数", len(heads))
    print("首", heads[0][1:], "末", heads[-1][1:])
    cls = collections.Counter(h[1] for h in heads)
    print("部类", dict(cls))

    # ---- 配对 ----
    print("\n=== 目录/正文配对 ===")
    print("目录 %d 条 vs 正文 %d 条" % (len(toc), len(heads)))
    n = min(len(toc), len(heads))
    mis = []
    for k in range(n):
        a = (cn2int(toc[k][1]), toc[k][2], toc[k][3])
        b = (cn2int(heads[k][2]), heads[k][3], (heads[k][4] or "").strip())
        # 目录部类文本 vs 正文部类文本
        if a[0] != b[0] or a[1] != b[1]:
            mis.append((k, toc[k], heads[k]))
    print("序号/上下卷不一致", len(mis))
    for k, a, b in mis[:15]:
        print("   #%d 目 卷%s%s %s | 文 %s第%s%s %s" % (k, a[1], a[2], a[3], b[1], b[2], b[3], b[4]))

    # 部类文本比对（本纪/志/列传序号）
    def cls_no(txt):
        m = re.search(r"第?([%s]+)$" % CN, txt)
        return cn2int(m.group(1)) if m else None
    bad = []
    for k in range(n):
        ta, tb = toc[k][3], (heads[k][4] or "")
        if cls_no(ta) != cls_no(tb):
            bad.append((k + 1, ta, tb))
    print("部类序号不一致", len(bad))
    for x in bad[:15]:
        print("   #%d %s | %s" % x)

    # ---- 各卷字数 ----
    sizes = []
    for k, h in enumerate(heads):
        nxt = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        seg = "\n".join(lines[h[0] + 1:nxt])
        sizes.append((h[0], "卷%s%s %s第%s%s %s" % (toc[k][1] if k < len(toc) else "?",
                     toc[k][2] if k < len(toc) else "", h[1], h[2], h[3], h[4]),
                      len(re.findall(r"[\u4e00-\u9fff]", seg))))
    tot = sum(x[2] for x in sizes)
    print("\n=== 正文字数 ===")
    print("合计汉字", tot)
    print("最长", max(sizes, key=lambda x: x[2])[:2], max(x[2] for x in sizes))
    print("最短5", [(x[1], x[2]) for x in sorted(sizes, key=lambda x: x[2])[:5]])
    print("超大卷(>3万)", [(x[1], x[2]) for x in sizes if x[2] > 30000])
    print("空卷", [(x[1], x[2]) for x in sizes if x[2] < 200])

    # ---- 异常字符 ----
    print("\n=== 异常字符 ===")
    pua = collections.Counter(c for c in s if 0xE000 <= ord(c) <= 0xF8FF)
    print("PUA 种类", len(pua), "处数", sum(pua.values()))
    for ch, c in pua.most_common():
        i = s.find(ch)
        print("  %s %3d %r" % (hex(ord(ch)), c, s[max(0, i - 14):i + 16]))
    ext = collections.Counter(c for c in s if 0x3400 <= ord(c) <= 0x4DBF or 0x20000 <= ord(c) <= 0x2FA1F)
    print("\n扩展A+ 种类", len(ext), "处数", sum(ext.values()), [(hex(ord(k)), v) for k, v in ext.most_common(20)])
    print("问号 ？", s.count("？"))
    br = collections.Counter(re.findall(r"[\[［][^\[\]［］]{1,8}[\]］]", s))
    print("方括号", br.most_common(10))
    lat = collections.Counter(c for c in s if 0xFF21 <= ord(c) <= 0xFF5A)
    print("全角大写拉丁", lat.most_common(20))
    return sizes


if __name__ == "__main__":
    main()
