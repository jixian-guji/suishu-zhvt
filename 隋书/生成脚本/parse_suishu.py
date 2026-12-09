# -*- coding: utf-8 -*-
"""《隋书》底本解析器：殆知阁 史藏/正史/隋书.txt → vols.json

底本结构（与旧唐书相近，须专门处理）：
  1. 开头 85 行「卷X 部类第N」为总目，无篇名。
  2. 正文卷首为「部类第N[　篇名]」，不含「卷」字；
     本纪 5 卷、志 30 卷有篇名，列传 50 卷中 33 卷无篇名（底本如此）。
  3. 底本无卷末校勘记、无方括号编号（仅 1 处方括号，属正文）。
  4. 正文段以两个全角空格起行；论赞「史臣曰」53 处、「赞曰」3 处须切段。
  5. 总目后「附录 宋本原跋」为非正文，剥除。

输出字段（与 build_quanben.py 一致）：
  no      段序号 1..85（= 册内排序键，非卷号）
  juanstr 卷N
  bu      部类第N
  title   部类第N[　篇名]
  short   书口／目录用短名：帝紀一／志五／列傳五十
  paras   正文段落
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "C:/git/daizhigev20/史藏/正史/隋书.txt"

CN = "〇零一二三四五六七八九十百"
TOC_RE = re.compile(r"^卷([%s]+)\s+(帝纪|志|列传)第?([%s]+)$" % (CN, CN))
HEAD_RE = re.compile(r"^(帝纪|志|列传)第?([%s]+)(?:[　 ]+(.*))?$" % CN)
LUN_KW = r"史臣曰|赞曰"
LUN_SPLIT = re.compile(r"(?=%s)" % LUN_KW)


def cn2int(s):
    d = {c: i for i, c in enumerate("〇一二三四五六七八九")}
    d["零"] = 0
    if not s:
        return 0
    if s == "十":
        return 10
    if "百" in s:
        a, _, b = s.partition("百")
        h = (d.get(a, 0) if a else 1) * 100
        return h + (cn2int(b) if b else 0)
    if "十" in s:
        a, _, b = s.partition("十")
        t = (d.get(a, 1) if a else 1) * 10
        return t + (d.get(b, 0) if b else 0)
    return d.get(s, 0)


def int2cn(n):
    d = "〇一二三四五六七八九"
    if n < 10:
        return d[n]
    if n < 20:
        return "十" + (d[n % 10] if n % 10 else "")
    if n < 100:
        return d[n // 10] + "十" + (d[n % 10] if n % 10 else "")
    return str(n)


def parse():
    lines = open(SRC, encoding="utf-8").read().split("\n")

    # ---- 总目 ----
    toc, last = [], -1
    for i, l in enumerate(lines):
        m = TOC_RE.match(l.strip())
        if m:
            toc.append(m.groups())
            last = i
        elif toc and i > last + 1:
            break
    assert len(toc) == 85, "目录 %d 条，应为 85" % len(toc)

    # ---- 正文卷首（总目之后，放宽篇名） ----
    heads = []
    for i in range(last + 1, len(lines)):
        t = lines[i].strip()
        if not t or len(t) > 60:
            continue
        m = HEAD_RE.match(t)
        if m:
            heads.append((i, m.group(1), m.group(2), (m.group(3) or "").strip()))
    assert len(heads) == len(toc), "目录 %d 条 vs 正文 %d 段" % (len(toc), len(heads))

    vols = []
    for k, (i, cls, seq, name) in enumerate(heads):
        juan, tcls, tseq = toc[k]
        if (cn2int(seq), cls) != (cn2int(tseq), tcls):
            raise SystemExit("第 %d 段不符：目录 卷%s %s第%s / 正文 %s第%s"
                             % (k + 1, juan, tcls, tseq, cls, seq))

        nxt = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        paras = []
        for l in lines[i + 1:nxt]:
            t = l.strip()
            if not t:
                continue
            if t.startswith("附录"):
                break
            paras.append(t)

        # 论赞切段：史臣曰／赞曰 夹在段中时单独成段
        cut = []
        for p in paras:
            idx = [m.start() for m in LUN_SPLIT.finditer(p)]
            if not idx or (len(idx) == 1 and idx[0] == 0):
                cut.append(p)
                continue
            bounds = idx if idx[0] == 0 else [0] + idx
            for a, b in zip(bounds, bounds[1:] + [len(p)]):
                cut.append(p[a:b].strip())
        paras = [p for p in cut if p]

        bu = cls + "第" + seq
        title = bu + ("　" + name if name else "")
        short = cls + int2cn(cn2int(seq))
        vols.append({
            "no": k + 1,
            "juanstr": "卷" + juan,
            "bu": bu,
            "title": title,
            "short": short,
            "paras": paras,
        })
    return vols


def main():
    vols = parse()
    json.dump(vols, open(os.path.join(HERE, "vols.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    han = re.compile(r"[\u4e00-\u9fff]")
    tot = sum(len(han.findall("".join(v["paras"]))) for v in vols)
    print("段数", len(vols), "首", vols[0]["juanstr"], vols[0]["title"],
          "末", vols[-1]["juanstr"], vols[-1]["title"])
    print("正文汉字", tot)
    print("空段卷", [(v["no"], v["juanstr"]) for v in vols if not v["paras"]])
    print("有篇名", sum(1 for v in vols if v["title"] != v["bu"]),
          "无篇名", sum(1 for v in vols if v["title"] == v["bu"]))
    lun = sum(1 for v in vols for p in v["paras"] if re.match(r"^(%s)" % LUN_KW, p))
    print("论赞独立段", lun)
    ws = [len(han.findall("".join(v["paras"]))) for v in vols]
    print("各卷字数", list(zip([v["juanstr"] for v in vols], ws)))


if __name__ == "__main__":
    main()
