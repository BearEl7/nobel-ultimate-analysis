#!/usr/bin/env python3
"""头两传、切入方式、cutter、handler、拍档。数据来自 dashboard_data/（先跑 dashboard_data/build.py）。
用法：python3 analysis/advanced.py"""
import json, os, re, glob, collections as C
H = os.path.dirname(os.path.abspath(__file__))
J = lambda n: json.load(open(os.path.join(H, '..', 'dashboard_data', n + '.json')))
P, PO, PT, NT = J('passes'), J('possessions'), J('points'), J('cuts_not_thrown')
pct = lambda a, b: f'{a}/{b}（{a/b:.0%}）' if b else '0/0'
nm = lambda x: re.sub(r'（.*?）|\(.*?\)', '', str(x or '')).strip().rstrip('?？').strip()
print('## 头两传就丢')
for k in ('对方开盘', '我们 D 后', '对手失误后'):
    r = [x for x in PO if x['start_kind'] == k]
    print('|', k, '|', len(r), '|', sum(not x['scored'] and x['passes'] <= 2 for x in r), '|', sum(x['scored'] for x in r), '|')
print('## 切入方式：接盘成功 / 获传')
for k, v in C.Counter(x['cut_kind'] for x in P).most_common():
    print('|', k, '|', pct(sum(x['ok'] for x in P if x['cut_kind'] == k), v), '|')
print('## huck');
for n, v in C.Counter(x['from'] for x in P if x['type'] == 'huck').most_common():
    print('|', n, '|', pct(sum(x['ok'] for x in P if x['type'] == 'huck' and x['from'] == n), v), '|')
hs, on = {}, {}
for f in glob.glob(os.path.join(H, '..', 'play_by_play', '*比*.json')):
    d = json.load(open(f)); hs[d['score_after']] = {nm(h) for h in d.get('handlers', [])} - {''}
for p in PT: on[p['score']] = set(p['on_field'].split('、'))
spoken = {c['point'] for c in NT}
print('有未获传记录的分:', len(spoken), '没有 handler 名单的分:', [k for k in on if not hs.get(k)])
print('## cutter（只算有未获传记录的分）')
names = sorted({n for v in on.values() for n in v})
rows = []
for n in names:
    ps = [k for k in on if n in on[k] and n not in hs[k] and hs[k]]
    sp = [k for k in ps if k in spoken]
    g = [x for x in P if x['to'] == n and x['to_role'] == 'cutter' and x['point'] in sp]
    u = sum(c['who'] == n and c['role'] == 'cutter' for c in NT)
    if len(sp) >= 3: rows.append((len(g) + u, n, len(ps), len(sp), len(g), sum(x['ok'] for x in g), u))
for t, n, a, b, g, o, u in sorted(rows, key=lambda r: -r[0] / r[3]):
    print(f'| {n} | {a} | {b} | {t} | {t/b:.1f} | {g} | {o} | {u} | {g/t if t else 0:.0%} |')
print('## handler')
for n, v in C.Counter(x['from'] for x in P if x['from_role'] == 'handler').most_common():
    r = [x for x in P if x['from'] == n and x['from_role'] == 'handler']; b = [x for x in r if not x['ok']]
    ty = lambda k: (lambda q: f"{sum(x['ok'] for x in q)}/{len(q)}")([x for x in r if x['type'] == k])
    hp = sum(n in on[k] and n in hs[k] for k in on)
    print(f"| {n} | {hp} | {pct(sum(x['ok'] for x in r), v)} | {sum(x['turnover_kind']=='被D' for x in b)} | {sum(x['turnover_kind']=='传飞' for x in b)} | {sum(x['turnover_kind']=='没接到' for x in b)} | {sum(x['to']==n and x['ok'] and x['to_role']=='handler' for x in P)} | {ty('reset')} | {ty('短传')} | {ty('中距离')} | {ty('huck')} |")
print('## 拍档'); print(C.Counter(tuple(sorted((x['from'], x['to']))) for x in P if x['ok']).most_common(6))
ok = [x for x in P if x['ok']]; print('成功', len(ok), '尝试', len(P), C.Counter(x['from'] for x in ok).most_common(4))
print('## 得分'); print([(x['point'], x['from'], x['to'], x['type']) for x in P if x['goal']]); print('助攻', C.Counter(x['from'] for x in P if x['goal']))
best = (0,)
for x in P:
    run = 0 if x['seq'] == 1 else run
    run = run + 1 if x['ok'] else 0
    best = max(best, (run, x['point'], x['poss']))
print('一次盘权内最长连续成功', best, '最长盘权', sorted(((x['passes'], x['point'], x['end']) for x in PO), reverse=True)[:3])
print('盘权最多的分', sorted(((p['our_poss'] + p['their_poss'], p['score']) for p in PT), reverse=True)[:3])
seq = ''.join('W' if p['we_scored'] else 'L' for p in PT); print(seq, '得分后下一分输', sum(seq[i:i+2] == 'WL' for i in range(24)), '/', sum(c == 'W' for c in seq[:-1]))
print('## Karen')
for p in PT:
    if 'Karen' in on[p['score']]:
        k = p['score']; t = [x for x in P if x['point'] == k and x['from'] == 'Karen']; r = [x for x in P if x['point'] == k and x['to'] == 'Karen']
        u = C.Counter(c['cut_kind'] for c in NT if c['point'] == k and c['who'] == 'Karen')
        print(f"| {k} | {p['start_cn']} | {p['outcome']} | {sum(x['ok'] for x in t)}/{len(t)} | {len(r)} | {sum(x['ok'] for x in r)} | {sum(u.values())} {dict(u)} | {k in spoken} |")
