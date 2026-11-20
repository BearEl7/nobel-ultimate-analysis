"""生成复盘报告额外的数据：timeline / opp / （点评和复盘由 commentary.json、stories.json 手写）。用法：python3 build_report.py"""
import json, glob, os, re, collections as C
HERE = os.path.dirname(os.path.abspath(__file__))
PBP = os.path.join(HERE, '..', 'play_by_play')
ALIAS = {'黑人': '白7', '黑人（白队）': '白7', '国手': '台湾国手女生', '黄毛': '金毛', '无衣服男': '灰T橙鞋', '吴一男': '灰T橙鞋',
         '面罩女': '白长袖戴帽女', '短发女生': '白长袖戴帽女', '白24': '白长袖戴帽男', '白52': '粉裤子', '黑哥': '白7', '03B': '白7',
         '快男': '白衣黑裤无手套男', '白衣黑裤无手套': '白衣黑裤无手套男'}
TERM = {'被D': '被拦截', '传飞': '传盘失准', '没接到': '接盘失误', '失误': '传盘失误'}

def onm(x):
    x = str(x or '').strip()
    m = re.match(r'^(.*?)（(.*?)）', x)
    base = (m.group(1) if m else x).strip().rstrip('?？').strip()
    inner = m.group(2) if m else ''
    for k in (base, inner.split('，')[0].split(',')[0].strip()):
        if k in ALIAS: return ALIAS[k]
    if base.startswith('白7'): return '白7'
    return ALIAS.get(base, base) or '?'

def nm(x):
    return re.sub(r'（.*?）|\(.*?\)', '', str(x or '')).strip().rstrip('?？').strip()

def team(P):
    return P.get('team') or ('Nobel' if P.get('passes') else '白队')

files = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(os.path.join(PBP, '*比*.json'))}
order = sorted(files, key=lambda k: files[k]['point'])
timeline, opp = [], []
for k in order:
    d = files[k]; sc = d['score_after']
    for i, P in enumerate(d['possessions'], 1):
        us = team(P) == 'Nobel'
        to = P.get('turnover') or {}
        if us:
            ps = P.get('passes', []); last = ps[-1] if ps else {}
            if last.get('result') == '得分':
                end, by = '得分', nm(last.get('to'))
            else:
                tk = (last.get('to_kind') or to.get('to_kind') or '?').rstrip('?')
                end = TERM.get(tk, tk or '?')
                by = onm(last.get('D_by')) if tk == '被D' and last.get('D_by') else (nm(last.get('to')) if tk == '没接到' else nm(last.get('from')))
            n = len(ps)
        else:
            ev = P.get('opp_events', []); s = P.get('opp_score') or {}
            n = len(ev) + len(s.get('passes', []))
            if P.get('end') == '得分' or s:
                end, by = '得分', onm(s.get('scorer'))
            else:
                tk = str(to.get('to_kind') or '?').rstrip('?')
                end = TERM.get(tk, tk or '?')
                by = nm(to.get('D')) if to.get('D') and tk == '被D' else ''
            for e in ev:
                a, _, b = str(e.get('who', '')).partition('→')
                if not b: continue
                opp.append({'point': sc, 'from': onm(a), 'to': onm(b), 'type': str(e.get('type', '?')), 'ok': int(e.get('result') == '完成'), 'goal': 0})
            for j, x in enumerate(s.get('passes', [])):
                last = j == len(s['passes']) - 1
                opp.append({'point': sc, 'from': onm(x.get('from')), 'to': onm(x.get('to')), 'type': str(x.get('type', '?')), 'ok': 1, 'goal': int(last)})
        timeline.append({'point': sc, 'n': d['point'], 'pi': i, 'team': '我们' if us else '对方', 'passes': n, 'end': end, 'by': by})
for name, rows in (('timeline', timeline), ('opp', opp)):
    json.dump(rows, open(os.path.join(HERE, name + '.json'), 'w'), ensure_ascii=False, indent=1)
    print(name, len(rows))
