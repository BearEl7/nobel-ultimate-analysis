"""全部 25 分的一致性检查。用法：python3 audit.py"""
import json, glob, re, collections as C
def clean(n): return re.sub(r'（.*?）|\(.*?\)|\?','',str(n)).strip()
files=sorted(glob.glob('*比*.json'),key=lambda f: json.load(open(f))['point'])
prev=None; issues=C.defaultdict(list)
def tsec(t):
    m=re.search(r'(\d+):(\d+(?:\.\d+)?)',str(t)); return int(m.group(1))*60+float(m.group(2)) if m else None
for f in files:
    d=json.load(open(f)); k=f[:-5]; I=issues[k]
    us,them=map(int,d['score_after'].split(':'))
    # start O/D 规则
    if prev:
        pu,pt=prev
        exp = 'O' if them>pt and False else None
    on=[clean(x) for n in d['on_field'] for x in n.split('→')]
    on=[x for x in on if x]
    if len(set(on))!=7: I.append(f'上场 {len(set(on))} 人：{on}')
    for h in d.get('handlers',[]):
        if clean(h) not in on: I.append(f'handler {h} 不在上场名单')
    if not d.get('handlers'): I.append('没有 handlers')
    we=d['result'] in ('hold','break')
    P=d['possessions']; last=P[-1]
    lastours = bool(last.get('passes')) and (last.get('team','Nobel')=='Nobel')
    if we and not (last.get('passes') and last['passes'][-1]['result']=='得分'): I.append('我们得分但最后一传不是得分')
    if not we and last.get('team')=='Nobel': I.append('对方得分但最后盘权是我们的')
    lt=-1
    for pi,Pp in enumerate(P):
        ours = Pp.get('team')=='Nobel' or (not Pp.get('team') and Pp.get('passes'))
        ps=Pp.get('passes',[])
        if ours:
            for j,x in enumerate(ps):
                for who in (x['from'],x['to']):
                    c=clean(who)
                    if c and c not in on and not who.startswith('?') and '白' not in who and '对方' not in who and c not in ('-',):
                        I.append(f"{x.get('t')} {who} 不在上场名单")
                if j>0 and ps[j-1]['result'] in ('完成',) and clean(ps[j-1]['to']) and clean(x['from']) and clean(ps[j-1]['to'])!=clean(x['from']):
                    I.append(f"传接断开：{ps[j-1]['from']}→{ps[j-1]['to']} 之后是 {x['from']}→{x['to']}（{x.get('t')}）")
                if j<len(ps)-1 and x['result'] not in ('完成',):
                    I.append(f"{x.get('t')} 结果是 {x['result']} 但后面还有传盘")
                for fld in ('type','cut','zone'):
                    v=x.get(fld)
                    if not v or '?' in str(v): I[:0]=[] ; issues[k+'#缺'].append(fld)
                s=tsec(x.get('t'))
                if s is not None:
                    if s+3<lt: I.append(f"时间倒退：{x.get('t')}")
                    lt=max(lt,s)
            if ps and ps[-1]['result'] not in ('得分',) and pi==len(P)-1: I.append('最后一传不是得分')
    prev=(us,them)
for k,v in issues.items():
    if k.endswith('#缺'): continue
    print('==',k); [print('  ',x) for x in v]
print('\n缺字段（type/cut/zone 为空或带 ?）:')
for k,v in issues.items():
    if k.endswith('#缺'): print('  ',k[:-2],dict(C.Counter(v)))
