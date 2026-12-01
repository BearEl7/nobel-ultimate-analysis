#!/usr/bin/env python3
"""读本目录所有比分 JSON，打印每分汇总和每人统计。用法：python3 stats.py"""
import json, glob, os, re
from collections import Counter, defaultdict

DIR = os.path.dirname(os.path.abspath(__file__))
OK = {"完成", "得分"}


def team(p):
    """没写队名的盘权：有我们的传盘就算我们的"""
    return p.get("team") or ("Nobel" if p.get("passes") else "白队")


def clean(n):
    return (n or "?").rstrip("?") or "?"

files = sorted(f for f in glob.glob(os.path.join(DIR, "*比*.json")))
P = defaultdict(Counter)  # 每人
plays = Counter()
print("=== 每分 ===")
for f in files:
    d = json.load(open(f))
    for part in (q for n in d.get("on_field", []) for q in n.split("→")):
        n = re.sub(r"（.*?）|\(.*?\)", "", part).strip()   # “Ocean（15）” → “Ocean”；中途换人两个都算
        if n and n != "?": plays[n] += 1
    nob = [p for p in d["possessions"] if team(p) == "Nobel"]
    passes = [x for p in nob for x in p.get("passes", []) if not x.get("note", "").startswith("占位")]
    comp = sum(x["result"] in OK for x in passes)
    dirs = Counter(x.get("dir", "?") for x in passes)
    types = Counter(x.get("type", "?") for x in passes)
    tos = [x for x in passes if x["result"] not in OK]
    ds = [p["turnover"]["D"] for p in d["possessions"] if team(p) != "Nobel" and "turnover" in p and p["turnover"].get("D")]
    print(f"{d['score_after']:>6} | 球权 {len(nob)} | 传 {len(passes)} 完成 {comp} | 失误 {len(tos)} | "
          f"方向 {dict(dirs)} | 类型 {dict(types)} | 起点 {[p.get('start_how') for p in nob]}")
    for i, x in enumerate(passes):
        a, b = clean(x["from"]), clean(x["to"])
        P[a]["传"] += 1; P[a]["传_" + x.get("type", "?")] += 1; P[a]["向_" + x.get("dir", "?")] += 1
        if x["result"] in OK:
            P[a]["传成"] += 1; P[b]["接"] += 1
        elif x.get("to_kind") == "没接到":
            P[b]["掉盘"] += 1   # 掉盘算接盘人
        else:
            P[a]["失误"] += 1
        if x["result"] == "得分":
            P[a]["助攻"] += 1; P[b]["得分"] += 1
            if i > 0 and passes[i-1]["result"] in OK and clean(passes[i-1]["to"]) == a:
                P[clean(passes[i-1]["from"])]["二助"] += 1
    for n in ds: P[n]["D"] += 1

print("\n=== 每人（只算已做的分）===")
cols = ["上场", "得分", "助攻", "二助", "D", "传", "传成", "完成率", "失误", "接", "掉盘", "huck", "reset", "往前%"]
print(" ".join(f"{c:>5}" for c in ["名字"] + cols))
for n in sorted(set(P) | set(plays), key=lambda k: -(P[k]["传"] + P[k]["接"])):
    if n == "?": continue
    c = P[n]; t = c["传"]
    row = [plays[n], c["得分"], c["助攻"], c["二助"], c["D"], t, c["传成"],
           f"{c['传成']/t:.0%}" if t else "-", c["失误"], c["接"], c["掉盘"], c["传_huck"], c["传_reset"],
           f"{c['向_前']/t:.0%}" if t else "-"]
    print(f"{n:>5} " + " ".join(f"{str(v):>5}" for v in row))
