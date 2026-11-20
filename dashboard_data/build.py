"""从 play_by_play/*.json 生成网页报告用的 5 个数据文件。用法：python3 build.py"""
import json, glob, os, re, collections as C

HERE = os.path.dirname(os.path.abspath(__file__))
PBP = os.path.join(HERE, '..', 'play_by_play')
OURS = ['1比3', '2比4', '3比5', '4比6', '5比8', '6比10', '7比11', '8比11', '9比13', '10比14']
NUM = {'Jalen': '1', 'Jenny': '3', 'Lita': '98', '超超': '67', 'Ocean': '15', '黄承波': '11', 'William': '99',
       '哈兰德': '9', 'Anthony': '8', '苗哥': '23', 'Leo': '22', 'Frank': '79', 'Kiera': '12', 'Matt': '21',
       'Yi哥': '25', 'Karen': '7', 'Paul': '17', 'Johnny': '', 'Shawn': ''}
OUTCOME = {'hold': '我们保发', 'break': '我们 break', '被break': '被 break', '对方保发': '对方保发'}


def names(on):
    out = []
    for n in on:
        for part in n.split('→'):
            p = re.sub(r'（.*?）|\(.*?\)', '', part).strip()
            if p and p != '?':
                out.append(p)
    return out


def team(P):
    return P.get('team') or ('Nobel' if P.get('passes') else '白队')


def cut_kind(c):
    c = (c or '?').strip()
    if c in ('handler 倒盘', 'reset'): return 'handler 倒盘 / reset'
    if '端区' in c or 'end zone' in c: return '端区切入'
    if c.startswith('under') or c.startswith('in') or c.startswith('回切'): return 'under'
    if c.startswith('deep'): return 'deep'
    if c.startswith('upline'): return 'upline'
    if c.startswith('continuation'): return 'continuation'
    if c == '横传': return '横传'
    if c.startswith('give'): return 'give-and-go'
    return '其他'


def zy(z):
    z = str(z or '')
    for k in ('端区', '前场', '中场', '后场'):
        if z.startswith(k): return k
    return '?'


def ptype(t):
    t = {'hammer': 'huck', 'huck?': 'huck', '长传（大距离）': 'huck', '中远距离': '中距离', '高盘 reset': 'reset'}.get(t, t)
    return 'reset' if str(t).startswith('reset') else t


files = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(os.path.join(PBP, '*比*.json'))}
order = sorted(files, key=lambda k: files[k]['point'])

# ---------- points ----------
points, pl = [], C.defaultdict(C.Counter)
for k in order:
    d = files[k]
    us, them = map(int, d['score_after'].split(':'))
    line = d.get('line', '?')
    line = '横排' if line.startswith('横排') else ('竖排' if line.startswith('竖排') else '不明')
    on = names(d['on_field'])
    ours = sum(team(P) == 'Nobel' for P in d['possessions'])
    scored = d['result'] in ('hold', 'break')
    points.append({'n': d['point'], 'score': d['score_after'], 'us': us, 'them': them, 'start': d['start'],
                   'start_cn': '进攻开局' if d['start'] == 'O' else '防守开局', 'line': line,
                   'outcome': OUTCOME[d['result']], 'we_scored': int(scored), 'our_poss': ours,
                   'their_poss': len(d['possessions']) - ours, 'detailed': int(k in OURS),
                   'on_field': '、'.join(on), 'missing_players': 7 - len(on)})
    for p in on:
        c = pl[p]
        c['pts'] += 1; c[d['start']] += 1
        c['pm'] += 1 if scored else -1
        if d['start'] == 'O': c['o_hold'] += scored
        else: c['d_break'] += scored
    for P in d['possessions']:
        to = P.get('turnover') or {}
        if team(P) != 'Nobel' and to.get('D') and to['D'] != '?':
            pl[to['D'].rstrip('?')]['d25'] += 1

# ---------- passes / possessions / cuts (all 25 points) ----------
def nm(x):
    return re.sub(r'（.*?）|\(.*?\)', '', str(x or '')).strip().rstrip('?？').strip()


passes, poss, spoken = [], [], []
st = C.defaultdict(C.Counter)
for k in order:
    d = files[k]
    we = int(d['result'] in ('hold', 'break'))
    H = set(nm(h) for h in d.get('handlers', []) if nm(h))
    prev = None; first = True; pi_ours = 0
    for pi, P in enumerate(d['possessions']):
        ps = [dict(x, **{'from': nm(x.get('from')), 'to': nm(x.get('to'))}) for x in P.get('passes', [])] if team(P) == 'Nobel' else []
        if not ps:
            to = P.get('turnover') or {}
            if to.get('D') and to['D'] != '?':
                st[to['D'].rstrip('?')]['d10'] += 1
            prev = to; continue
        pi_ours += 1
        if first and d['start'] == 'O' and pi == 0: sk = '对方开盘'
        elif prev and prev.get('D'): sk = '我们 D 后'
        else: sk = '对手失误后'
        first = False
        if d['score_after'] == '7:11' and pi >= 4:
            H = (H - {'Anthony'}) | {'Frank'}
        last = ps[-1]
        end = '得分' if last['result'] == '得分' else (last.get('to_kind') or '?')
        if end == '没接到?': end = '没接到'
        poss.append({'point': d['score_after'], 'we_scored': we, 'poss': pi_ours, 'start_kind': sk, 'line': '横排' if '横排' in d['line'] else '竖排',
                     'passes': len(ps), 'end': end, 'last_type': ptype(last['type']), 'scored': int(end == '得分')})
        comp = [x for x in ps if x['result'] in ('完成', '得分')]
        for j, x in enumerate(ps, 1):
            ok = x['result'] in ('完成', '得分')
            tk = x.get('to_kind') or ''
            if tk == '没接到?': tk = '没接到'
            fault = '' if ok else (x['to'] if tk == '没接到' else x['from'])
            passes.append({'id': f"{d['score_after']}-{pi_ours}-{j}", 'point': d['score_after'], 'we_scored': we, 'poss': pi_ours, 'seq': j,
                           't': x.get('t', ''), 'from': x['from'], 'to': x['to'], 'type': ptype(x['type']),
                           'cut': x.get('cut', ''), 'cut_kind': cut_kind(x.get('cut')), 'ok': int(ok),
                           'result': x['result'], 'turnover_kind': tk if not ok else '', 'fault': fault,
                           'D_by': x.get('D_by', '') or '', 'from_role': 'handler' if x['from'] in H else 'cutter',
                           'to_role': 'handler' if x['to'] in H else 'cutter', 'goal': int(x['result'] == '得分'),
                           'zone': x.get('zone', '') or '', 'zone_y': zy(x.get('zone'))})
            s = st[x['from']]; s['thr'] += 1; s['thr_ok'] += ok
            if ptype(x['type']) == 'huck': s['huck'] += 1; s['huck_ok'] += ok
            if ok: st[x['to']]['catch'] += 1
            elif tk == '没接到': st[x['to']]['drop'] += 1
            else: s['tov'] += 1
        if end == '得分':
            st[last['to']]['goals'] += 1; st[last['from']]['ast'] += 1
            if len(comp) >= 2: st[comp[-2]['from']]['hast'] += 1
        for h in H: pass
    for h in H: st[h]['hpts'] += 1
    for p in names(d['on_field']): st[p]['pts10'] += 1
    for c in d.get('cuts_spoken', []):
        if not c.get('thrown'):
            w = nm(c['who'])
            spoken.append({'point': d['score_after'], 'we_scored': we, 'who': w, 'cut_kind': cut_kind(c['kind']), 'role': 'handler' if w in H else 'cutter'})

# cuts per player x kind
CK = ['under', 'deep', 'upline', 'continuation', '端区切入']
cuts = []
for p in sorted(set(x['to'] for x in passes) | set(c['who'] for c in spoken)):
    for k in CK:
        # 获传 = 往他方向传了就算（接到、没接到、被打掉都算）
        a = sum(1 for x in passes if x['to'] == p and x['cut_kind'] == k)
        ok = sum(1 for x in passes if x['ok'] and x['to'] == p and x['cut_kind'] == k)
        b = sum(1 for c in spoken if c['who'] == p and c['cut_kind'] == k)
        if a or b:
            cuts.append({'player': p, 'cut_kind': k, 'thrown': a, 'caught': ok, 'not_thrown': b})

# partners
to_cnt = C.defaultdict(C.Counter); from_cnt = C.defaultdict(C.Counter)
for x in passes:
    if x['ok']:
        to_cnt[x['from']][x['to']] += 1; from_cnt[x['to']][x['from']] += 1


def top(c):
    if not c: return ''
    (n, v), = c.most_common(1)
    return f"{n}（{v} 次）"


BADGE = {'William': '发动机', 'Frank': '零失误', 'Yi哥': '抢断王', 'Jalen': '终结者', 'Anthony': '终结者',
         '超超': '稳定 handler', '苗哥': '竖排发动机', 'Ocean': '推进者', '哈兰德': 'break 功臣', 'Matt': '全能',
         'Jenny': '保发率最高之一', 'Lita': '进攻开局主力', 'Paul': '得分助攻', '黄承波': '防守贡献', 'Leo': '敢冲 deep',
         'Kiera': '上场最多之一', 'Karen': '横排常客', 'Johnny': '零失误', 'Shawn': '传接未记录'}
players = []
for p in sorted(pl, key=lambda p: (-pl[p]['pts'], p)):
    c, s = pl[p], st[p]
    players.append({'name': p, 'num': NUM.get(p, ''), 'pts': c['pts'], 'o_pts': c['O'], 'd_pts': c['D'], 'pm': c['pm'],
                    'o_hold': c['o_hold'], 'd_break': c['d_break'], 'd25': c['d25'], 'pts10': s['pts10'],
                    'handler_pts10': s['hpts'], 'goals': s['goals'], 'ast': s['ast'], 'hast': s['hast'],
                    'd10': s['d10'], 'thr': s['thr'], 'thr_ok': s['thr_ok'], 'huck': s['huck'], 'huck_ok': s['huck_ok'],
                    'tov': s['tov'], 'catch': s['catch'], 'drop': s['drop'], 'badge': BADGE.get(p, ''),
                    'top_to': top(to_cnt[p]), 'top_from': top(from_cnt[p])})

for name, rows in [('points', points), ('players', players), ('passes', passes), ('possessions', poss),
                   ('cuts', cuts), ('cuts_not_thrown', spoken)]:
    json.dump(rows, open(os.path.join(HERE, name + '.json'), 'w'), ensure_ascii=False, indent=1)
    print(name, len(rows))
