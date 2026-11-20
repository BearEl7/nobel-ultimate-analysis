"""我们得分的 10 分：逐传统计。用法：python3 stats10.py  （在 play_by_play/ 里运行）"""
import json, collections as C

PTS = ['1比3', '2比4', '3比5', '4比6', '5比8', '6比10', '7比11', '8比11', '9比13', '10比14']
TYPE = {'hammer': 'huck', 'huck?': 'huck'}  # hammer 只有 1 传，并入 huck（高空长传）


def cut_kind(c):
    c = (c or '?').strip()
    if c in ('handler 倒盘', 'reset'):
        return 'handler 倒盘 / reset'
    if '端区' in c or 'end zone' in c:
        return '端区切入'
    if c.startswith('under'):
        return 'under'
    if c.startswith('deep'):
        return 'deep'
    if c.startswith('upline'):
        return 'upline'
    if c.startswith('continuation'):
        return 'continuation'
    if c in ('横传',):
        return '横传'
    if c.startswith('give'):
        return 'give-and-go'
    if c.startswith('in') or c.startswith('回切'):
        return 'under'
    return '其他'


def handlers_for(d, pi):
    h = list(d.get('handlers', []))
    if d['score_after'] == '7:11' and pi >= 4:  # 第 5 次盘权起 Frank 和 Anthony 换位
        h = [x for x in h if x != 'Anthony'] + ['Frank']
    return set(h)


poss = []          # (point, start_kind, scored, line)
passes = []        # dict per pass with extra keys
spoken = []        # cuts not thrown
played = C.Counter(); goals = C.Counter(); ast = C.Counter(); hast = C.Counter(); Ds = C.Counter()
thr = C.Counter(); thr_ok = C.Counter(); tov_throw = C.Counter(); drop = C.Counter(); catch = C.Counter()
huck = C.Counter(); huck_ok = C.Counter(); handled = C.Counter()

for n in PTS:
    d = json.load(open(n + '.json'))
    for p in d['on_field']:
        played[p] += 1
    for h in d.get('handlers', []):
        handled[h] += 1
    prev = None
    first_ours = True
    for pi, P in enumerate(d['possessions']):
        ps = P.get('passes', [])
        if not ps:  # 对方盘权
            to = P.get('turnover') or {}
            if to.get('D') and to['D'] not in ('?',):
                Ds[to['D']] += 1
            prev = to
            continue
        if first_ours and d['start'] == 'O' and pi == 0:
            sk = '对方开盘'
        elif prev and prev.get('D'):
            sk = 'D 后'
        else:
            sk = '对手失误后'
        first_ours = False
        scored = ps[-1]['result'] == '得分'
        poss.append((n, sk, scored, d.get('line', '?')))
        H = handlers_for(d, pi)
        comp = [x for x in ps if x['result'] in ('完成', '得分')]
        if scored:
            goals[ps[-1]['to']] += 1
            ast[ps[-1]['from']] += 1
            if len(comp) >= 2:
                hast[comp[-2]['from']] += 1
        for x in ps:
            t = TYPE.get(x['type'], x['type'])
            ok = x['result'] in ('完成', '得分')
            kind = x.get('to_kind')
            rec = dict(x, T=t, ok=ok, point=n, K=cut_kind(x['cut']),
                       fromH=x['from'] in H, toH=x['to'] in H)
            passes.append(rec)
            thr[x['from']] += 1
            if t == 'huck':
                huck[x['from']] += 1
                huck_ok[x['from']] += ok
            if ok:
                thr_ok[x['from']] += 1
                catch[x['to']] += 1
            elif kind == '没接到':
                drop[x['to']] += 1
                thr_ok[x['from']] += 0
            else:
                tov_throw[x['from']] += 1
    for c in d.get('cuts_spoken', []):
        if not c.get('thrown'):
            spoken.append(dict(c, K=cut_kind(c['kind']), point=n))


def pct(a, b):
    return f"{a}/{b} = {round(100*a/b)}%" if b else '—'


print('## 盘权')
print('总盘权', len(poss), '打进', sum(s for *_, s, _ in poss))
by = C.defaultdict(lambda: [0, 0])
for _, sk, s, _ in poss:
    by[sk][0] += 1; by[sk][1] += s
for k, (a, b) in by.items():
    print(' ', k, a, b, pct(b, a))
byl = C.defaultdict(lambda: [0, 0, set()])
for n, _, s, l in poss:
    l = '横排' if '横排' in l else l
    byl[l][0] += 1; byl[l][1] += s; byl[l][2].add(n)
for k, (a, b, ns) in byl.items():
    print('  阵型', k, len(ns), '分', a, '盘权', pct(b, a))
per = C.Counter(n for n, *_ in poss)
print('  每分盘权', dict(per))

print('\n## 传盘类型')
tt = C.defaultdict(lambda: [0, 0, 0])
for x in passes:
    tt[x['T']][0] += 1; tt[x['T']][1] += x['ok']; tt[x['T']][2] += x['result'] == '得分'
for k, (a, b, g) in tt.items():
    print(' ', k, a, pct(b, a), '得分传', g)
print('  总', len(passes), '成功', sum(x['ok'] for x in passes))

print('\n## 失误')
bad = [x for x in passes if not x['ok']]
print(' ', len(bad), C.Counter(x.get('to_kind') for x in bad))
print('  类型', C.Counter(x['T'] for x in bad))
for x in bad:
    print('   ', x['point'], x['t'], x['from'], '→', x['to'], x['T'], x.get('to_kind'), x.get('D_by', ''), x.get('to_zone', ''))

print('\n## 切入：被传到 vs 没被传')
got = C.Counter(x['K'] for x in passes if x['ok'])
miss = C.Counter(c['K'] for c in spoken)
for k in sorted(set(got) | set(miss), key=lambda k: -(got[k] + miss[k])):
    print(' ', k, '传到', got[k], '没给', miss[k], pct(got[k], got[k] + miss[k]))
print('  注意 6:10、10:14 没记没给的跑位')

print('\n## 个人切入（被传到/没给）')
pg = C.defaultdict(C.Counter); pm = C.defaultdict(C.Counter)
for x in passes:
    if x['ok'] and x['K'] in ('under', 'deep', 'upline', 'continuation', '端区切入'):
        pg[x['to']][x['K']] += 1
for c in spoken:
    if c['K'] in ('under', 'deep', 'upline', 'continuation', '端区切入'):
        pm[c['who']][c['K']] += 1
for p in sorted(set(pg) | set(pm), key=lambda p: -(sum(pg[p].values()) + sum(pm[p].values()))):
    a, b = sum(pg[p].values()), sum(pm[p].values())
    print(' ', p, '传到', a, '没给', b, pct(a, a + b), '| 传到', dict(pg[p]), '| 没给', dict(pm[p]))

print('\n## handler / cutter')
hc = C.defaultdict(lambda: [0, 0])
for x in passes:
    k = ('H' if x['fromH'] else 'C') + '→' + ('H' if x['toH'] else 'C')
    hc[k][0] += 1; hc[k][1] += x['ok']
    hc['H出手' if x['fromH'] else 'C出手'][0] += 1; hc['H出手' if x['fromH'] else 'C出手'][1] += x['ok']
for k, (a, b) in hc.items():
    print(' ', k, pct(b, a))

print('\n## 个人')
people = sorted(set(played) | set(thr) | set(catch), key=lambda p: -(thr[p] + catch[p]))
print('人|上场|handler分|得分|助攻|二助|D|传成/传|huck成/传|传失误|接到|没接到')
for p in people:
    print(f"{p}|{played[p]}|{handled[p]}|{goals[p]}|{ast[p]}|{hast[p]}|{Ds[p]}|{thr_ok[p]}/{thr[p]}|{huck_ok[p]}/{huck[p]}|{tov_throw[p]}|{catch[p]}|{drop[p]}")
print('  D 只算我们得分的 10 分里对方盘权的 D；', dict(Ds))
