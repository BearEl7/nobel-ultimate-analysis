"""对方得分 15 分的核对清单（给 Jalen 口述用）。用法：python3 make_checklist.py → ../15分_核对清单.md"""
import json, glob, os, re
def tt(s):
    m=re.search(r'(约 ?)?\d+:\d+(\.\d+)?(-\d+:\d+(\.\d+)?)?',str(s or ''))
    return m.group(0) if m else '?'
OPP=['0比1','0比2','0比3','1比4','2比5','3比6','4比7','4比8','5比9','5比10','6比11','8比12','8比13','9比14','10比15']
q=lambda v: v is None or v=='' or '?' in str(v)
TM={'完成':'传盘成功','没接到':'接盘失误','没接到?':'接盘失误?','传飞':'传盘失准','传飞?':'传盘失准?','被D':'被防断（D）','被D?':'被防断（D）?','失误':'传盘失误','失误?':'传盘失误?'}
def T(v): return TM.get(str(v),v) if v else v
def cell(s): return str(s).replace('|','/').replace('\n',' ')
out=["# 对方得分的 15 分：逐传核对清单",
"",
"> 生成：2026-11-17，`play_by_play/make_checklist.py` 从各分 JSON 自动生成，改了 JSON 重新运行即可。",
"> 怎么用：每分先看**上场和 handler**，再按时间往下看。带 ❓ 的是我看不清或猜的，口述时按时间说就行，比如“0:54 是苗哥给 Frank，中距离 under”。",
"> 未获传的跑位也照之前的说法补（“0:30 黄承波 deep 未获传”）。",
"> 这 15 分镜头大多很远，盘看不到，能从视频定下来的主要是**时间、谁持盘、盘权在哪换的**。",
""]
tot_q=0
for k in OPP:
    d=json.load(open(k+'.json'))
    vid=os.path.basename(d.get('video',''))
    out.append(f"## 第 {d['point']} 分 · {d['score_after']} · {'进攻开局' if d['start']=='O' else '防守开局'} · {d.get('line','?')} · {d['result']}")
    out.append(f"视频：`{vid}`")
    out.append("")
    on='、'.join(d['on_field']); hs='、'.join(d.get('handlers',[])) or '❓ 没记'
    out.append(f"**上场**：{on}{' ❓' if any('?' in x for x in d['on_field']) or len(d['on_field'])<7 else ''}")
    out.append(f"**handler**：{hs}{' ❓' if q(hs) else ''}")
    if d.get('narration'): out.append(f"\n口述原话：{d['narration'][:160]}{'…' if len(d['narration'])>160 else ''}")
    out.append("")
    out.append("| 时间 | 发生了什么 | 待确认 |"); out.append("|---|---|---|")
    for P in d['possessions']:
        ours = P.get('team')=='Nobel' or (not P.get('team') and P.get('passes'))
        st=P.get('start','') or ''
        if ours:
            out.append(f"| {tt(st)} | **我们拿盘**：{cell(P.get('start_how',''))}。{cell(st)} | {'❓ 怎么拿到的' if q(P.get('start_how')) else ''} |")
            for x in P['passes']:
                desc=f"{x['from']} → {x['to']} · {x.get('type','?')} · 切入 {x.get('cut') or '?'} · {'失误' if x.get('to_kind') else T(x['result'])}" + (f"（{T(x.get('to_kind'))}{'，'+x['D_by'] if x.get('D_by') else ''}）" if x.get('to_kind') else '') + f" · {x.get('zone','?')}"
                flags=[n for n,v in [('谁传',x['from']),('传给谁',x['to']),('类型',x.get('type')),('切入',x.get('cut')),('结果',x['result'])] if q(v)]
                if flags: tot_q+=1
                out.append(f"| {cell(x.get('t','?'))} | {cell(desc)} | {'❓ '+'、'.join(flags) if flags else ''} |")
        else:
            out.append(f"| {tt(st)} | 白队拿盘：{cell(P.get('start_how',''))}。{cell(st)} | |")
            for e in P.get('opp_events',[]) or []:
                out.append(f"| {cell(e.get('t','?'))} | 白队：{cell(e.get('who','?'))} · {e.get('type','')} · {cell(e.get('note',''))[:80]} | |")
            to=P.get('turnover')
            if to:
                fl=[n for n,v in [('怎么丢的',to.get('to_kind')),('谁 D',to.get('D') if to.get('to_kind')=='被D' or not to.get('to_kind') or q(to.get('to_kind')) else 'x')] if q(v)]
                if fl: tot_q+=1
                out.append(f"| {cell(to.get('t','?'))} | 白队丢盘：{cell(to.get('how',''))}（{T(to.get('to_kind')) or '?'}，D：{to.get('D') or '—'}） | {'❓ '+'、'.join(fl) if fl else ''} |")
            o=P.get('opp_score')
            if o:
                for x in o.get('passes',[]):
                    out.append(f"| {cell(x.get('t','?'))} | 白队：{cell(x.get('from'))} → {cell(x.get('to'))} · {x.get('type','')} · {cell(x.get('note',''))} | |")
                out.append(f"| | **白队得分**：{cell(o.get('scorer','?'))}，{cell(o.get('how',''))} | {'❓ 谁得分' if q(o.get('scorer')) else ''} |")
    gaps=d.get('gaps',[])
    if gaps:
        out.append(""); out.append("**要你说的：**")
        for i,g in enumerate(gaps,1): out.append(f"{i}. `{g['t']}` {g['what']}")
        tot_q+=len(gaps)
    out.append(""); out.append("---"); out.append("")
out.insert(6,f"> 一共约 {tot_q} 处待确认。")
open('../15分_核对清单.md','w').write('\n'.join(out)); print('ok',tot_q)
