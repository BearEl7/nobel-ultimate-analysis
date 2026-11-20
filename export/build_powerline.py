# 生成 Powerline 离线网页：python3 export/build_powerline.py
import json, base64, re, collections
S = '/private/tmp/claude-503/-Users-meant1-Claude/d2db841e-05b7-46a1-904a-b84a8a65cf20/scratchpad'
PL = ['6:10', '6:11', '7:11', '8:11', '8:12', '8:13', '9:13', '9:14', '10:14', '10:15']
LINE = {p['score']: p['line'] for p in json.load(open('dashboard_data/points.json'))}
inPL = lambda s: s in PL
src = open('report/index.html').read().split('\n')
style = '\n'.join(src[1:91])
scripts = '\n'.join(src[340:])
J = lambda f: json.load(open(f))
P, Pt, Po = J('dashboard_data/passes.json'), J('dashboard_data/points.json'), J('dashboard_data/possessions.json')
T, St, Cn = J('report/timeline.json'), J('report/stories.json'), J('dashboard_data/cuts_not_thrown.json')

def summary(sel):
    pts = [p for p in Pt if sel(p['score'])]; ps = [x for x in P if sel(x['point'])]
    po = [x for x in Po if sel(x['point'])]; t = [x for x in T if sel(x['point'])]
    o = [p for p in pts if p['start'] == 'O']; d = [p for p in pts if p['start'] == 'D']
    hk = [x for x in ps if x['type'] == 'huck']
    return dict(n=len(pts), won=sum(p['we_scored'] for p in pts), o=len(o), oh=sum(p['we_scored'] for p in o),
                d=len(d), db=sum(p['we_scored'] for p in d), passes=len(ps), ok=sum(x['ok'] for x in ps),
                poss=len(po), sc=sum(x['scored'] for x in po),
                tov=sum(1 for x in t if x['team'] == '我们' and x['end'] != '得分'),
                D=sum(1 for x in t if x['team'] == '对方' and x['end'] == '被拦截'), huck=len(hk), huckok=sum(x['ok'] for x in hk))
a, b = summary(inPL), summary(lambda s: not inPL(s))
h, v = summary(lambda s: inPL(s) and LINE[s] == '横排'), summary(lambda s: inPL(s) and LINE[s] == '竖排')
pc = lambda x, y: round(100 * x / y) if y else 0
r1 = lambda x: round(x, 1)
def rows(a, b):
    f = lambda x, y, n: (pc(x, y), f"{x}/{y}")
    out = []
    for key, x1, y1, x2, y2 in [('得分率', a['won'], a['n'], b['won'], b['n']), ('进攻开局保发', a['oh'], a['o'], b['oh'], b['o']), ('防守开局 break', a['db'], a['d'], b['db'], b['d']),
                                ('传盘成功率', a['ok'], a['passes'], b['ok'], b['passes']), ('盘权打进率', a['sc'], a['poss'], b['sc'], b['poss']), ('huck 成功率', a['huckok'], a['huck'], b['huckok'], b['huck'])]:
        out.append(dict(key=key, unit='%', good='high', pl=pc(x1, y1), other=pc(x2, y2), pl_txt=f"{x1}/{y1}", other_txt=f"{x2}/{y2}"))
    out.append(dict(key='每分失误', unit='次', good='low', pl=r1(a['tov'] / a['n']), other=r1(b['tov'] / b['n']), pl_txt=f"{a['tov']} 次 / {a['n']} 分", other_txt=f"{b['tov']} 次 / {b['n']} 分"))
    out.append(dict(key='每分拦截', unit='次', good='high', pl=r1(a['D'] / a['n']), other=r1(b['D'] / b['n']), pl_txt=f"{a['D']} 次 / {a['n']} 分", other_txt=f"{b['D']} 次 / {b['n']} 分"))
    return out
cmp, cmp2 = rows(a, b), rows(h, v)
# 每个人在 powerline 里的数据
pts = [p for p in Pt if inPL(p['score'])]
ps = [x for x in P if inPL(x['point'])]; tl = [x for x in T if inPL(x['point'])]
pl = collections.OrderedDict()
for p in pts:
    for n in p['on_field'].split('、'):
        r = pl.setdefault(n, dict(name=n, pts=0, h=0, v=0, pm=0, thr=0, thr_ok=0, catch=0, drop=0, goals=0, ast=0, d=0, scored_pts=[]))
        r['pts'] += 1; r['pm'] += 1 if p['we_scored'] else -1; r['h' if p['line'] == '横排' else 'v'] += 1
        if p['we_scored']: r['scored_pts'].append(p['score'])
for x in ps:
    if x['from'] in pl: pl[x['from']]['thr'] += 1; pl[x['from']]['thr_ok'] += x['ok']
    if x['to'] in pl:
        if x['ok']: pl[x['to']]['catch'] += 1
        elif x['turnover_kind'] == '没接到': pl[x['to']]['drop'] += 1
    if x['goal']:
        pl[x['to']]['goals'] += 1; pl[x['from']]['ast'] += 1
for t in tl:
    if t['team'] == '对方' and t['end'] == '被拦截' and t['by'] in pl: pl[t['by']]['d'] += 1
players = sorted(pl.values(), key=lambda r: (-r['pts'], -r['pm'], r['name']))
for r in players: r['scored_pts'] = '、'.join(r['scored_pts'])
D = dict(passes=ps, points=pts, possessions=[x for x in Po if inPL(x['point'])], timeline=tl,
         stories=[s for s in St if s['score'] in PL], cuts_not_thrown=[x for x in Cn if inPL(x['point'])],
         players=players, cmp=cmp, cmp2=cmp2, opp=[], commentary=[])
# 只保留 powerline 几分的片段
keep = {'838fc738': 'chaochao_6-10', '1c0321c8': 'william_7-11', '007c2211': 'point_8-12', 'd9b1121c': 'johnny_9-13', '7be067c7': 'frank_10-14',
        'c715f295': 'yige_6-11', 'a7154101': 'matt_goal_8-11', '5607206e': 'shawn_8-13', '4607162b': 'point_10-15'}
def rep(m):
    k = m.group(1)[:8]
    return 'data:video/mp4;base64,' + base64.b64encode(open(f'{S}/small/{keep[k]}.mp4', 'rb').read()).decode() if k in keep else ''
scripts = re.sub(r'/_blob/([0-9a-f]{32})', rep, scripts)
V = lambda s, f, w: f'<b class="rp-num" data-draw="val" data-source="{s}" data-field="{f}" data-where="{w}">—</b>'
H = lambda t: '<p class="rp-howto"><b>怎么看</b>' + t + '</p>'
body = f'''
<div class="rp">
<header class="rp-hero" id="top">
  <div class="rp-eyebrow">NOBEL · 2026-11-14 · 对白队 · POWERLINE</div>
  <h1>Powerline：后半场 10 分</h1>
  <div class="rp-score">{a['won']} <span class="rp-them">: {a['n'] - a['won']}</span></div>
  <p>第 16 分起换成 powerline，横排、竖排轮流上，10 分打成 {a['won']}:{a['n'] - a['won']}，非 powerline（第 1–15 分）是 {b['won']}:{b['n'] - b['won']}。横排 powerline 管进攻：{h['n']} 分拿下 {h['won']} 分，传盘成功率 {pc(h['ok'], h['passes'])}%。竖排 powerline 管防守：{v['n']} 分拦截 {v['D']} 次，拿到全场唯一的 break，但拿回盘以后 {v['poss']} 次盘权只打进 {v['sc']} 次。</p>
  <p class="rp-muted">怎么算的：口述里第 16 分（5:10 → 6:10）开始组 powerline，之后横排、竖排上的都算。横排 5 分：6:10、7:11、8:12、9:13、10:14；竖排 5 分：6:11、8:11、8:13、9:14、10:15。6:11 口述说“疑似横排”、10:15 阵型没确认，这里都按竖排算。比分写的是这一分打完后的比分。</p>
</header>

<section class="rp-chapter" id="cmp">
  <div class="rp-chead"><div class="rp-eyebrow">一</div><h2>Powerline vs 非 powerline</h2></div>
  <div class="rp-card">
    {H('项目名在中间，往左的深蓝条是 powerline（第 16–25 分，共 10 分），往右的灰条是非 powerline（第 1–15 分，共 15 分）。每一行哪边做得更好，那边的数字就加粗。“每分失误”是越少越好。')}
    <div class="rp-chart" data-draw="butterfly" data-source="cmp" data-a="Powerline（10 分）" data-b="非 powerline（15 分）" data-ca="var(--rp-navy)" data-cb="var(--rp-opp)" style="min-height:330px"></div>
    <p class="rp-muted">传盘成功率几乎没变，进步在把盘打进和防守拦截上。</p>
  </div>
</section>

<section class="rp-chapter" id="split">
  <div class="rp-chead"><div class="rp-eyebrow">二</div><h2>横排管进攻，竖排管防守</h2></div>
  <div class="rp-card">
    {H('项目名在中间，往左的深蓝条是横排 powerline 的 5 分，往右的浅蓝条是竖排 powerline 的 5 分。每一行哪边做得更好，那边的数字就加粗。横排 5 分里 4 分是进攻开局，竖排 5 分里 4 分是防守开局，所以得分率不能直接比，主要看各自擅长什么。')}
    <div class="rp-chart" data-draw="butterfly" data-source="cmp2" data-a="横排 powerline" data-b="竖排 powerline" data-ca="var(--rp-navy)" data-cb="var(--rp-sky)" style="min-height:360px"></div>
    <p class="rp-muted">竖排拦截最多，但断下来以后传盘和打进都掉得很厉害：后半场丢的分，大多是竖排拦截后转换没打成。</p>
  </div>
</section>

<section class="rp-chapter" id="who">
  <div class="rp-chead"><div class="rp-eyebrow">三</div><h2>谁在 powerline 上</h2></div>
  <div class="rp-card">
    {H('每一列是一分（顶上 O = 进攻开局，D = 防守开局），每一行是一个人。竖着看一列 = 这一分上场的人；横着看一行 = 这个人上了哪几分。浅蓝是那一分我们得分，灰色是白队得分；最右边是 ±。横排、竖排是一分隔一分轮流上的：6:10 横排、6:11 竖排，以此类推。')}
    <div class="rp-scroll"><div class="rp-chart" data-draw="lineup" data-source="points players" style="min-height:360px"></div></div>
  </div>
  <div class="rp-card">
    <h3>每个人在这 10 分里的数据</h3>
    {H('“横排 / 竖排”是这个人在两条线上各上了几分。传盘写成 成功/尝试。只算这 10 分，不是全场。')}
    <div class="rp-scroll"><div data-draw="pltable" data-source="players"></div></div>
  </div>
</section>

<section class="rp-chapter" id="how">
  <div class="rp-chead"><div class="rp-eyebrow">四</div><h2>怎么打的</h2></div>
  <div class="rp-card">
    <h3>得分链：这 {a['won']} 分是怎么传进去的</h3>
    {H('三列从左到右是 二助 → 助攻 → 得分。一条彩带 = 一次得分，颜色是得分那一传的跑位。鼠标放上去只亮那一分。')}
    <div class="rp-legend" data-draw="cutlegend" data-source="goal_chain"></div>
    <div class="rp-chart" data-draw="chain" data-source="goal_chain" style="min-height:220px"></div>
  </div>
  <div class="rp-grid2">
    <div class="rp-card">
      <h3>每一格是一传</h3>
      {H('一个小方块 = powerline 的一次传盘，按类型分颜色。实心是成功，空心是丢盘。')}
      <div class="rp-legend" data-draw="wafflelegend" data-source="pass_types"></div>
      <div class="rp-chart" data-draw="waffle" data-source="passes" style="min-height:140px"></div>
    </div>
    <div class="rp-card">
      <h3>谁传给谁（成功的传盘）</h3>
      {H('左边每一行是传盘人，上面每一列是接盘人。横着看 = 他传给了谁；竖着看 = 他从谁手上接盘。格子越深传得越多。')}
      <div class="rp-scroll"><div class="rp-chart" data-draw="matrix" data-source="pairs" style="min-height:300px"></div></div>
    </div>
  </div>
</section>

<section class="rp-chapter" id="points">
  <div class="rp-chead"><div class="rp-eyebrow">五</div><h2>10 分逐一看</h2></div>
  <div class="rp-legend"><span><i style="background:var(--rp-sky)"></i>我们的盘权（宽度 = 传数）</span><span><i style="background:var(--rp-opp)"></i>对方的盘权</span><span>块下写的是这次盘权怎么结束</span></div>
  {H('每张卡片中间那一条是这一分的盘权，从左到右按时间。一块 = 一次盘权，浅蓝是我们拿盘、灰色是白队拿盘，块越宽这次盘权传得越多。卡片上写了这一分是横排还是竖排。')}
  <div class="rp-points" data-draw="pcards" data-source="points timeline stories"></div>
</section>
<p class="nb-note">离线版 · 数据来自 Jalen 口述和比赛视频 · 只含第 16 分起 powerline 的 10 分</p>
</div>
'''
extra = r'''
<script>
dash.draw('cmpbars', (el) => {
  if (!RP.ready(el, [el.dataset.source])) return;
  const rows = RP.rows(el.dataset.source), W = el.clientWidth || 340, lw = 106, rw = 112, bh = 16, gh = 50;
  el.replaceChildren(); const tip = RP.tip(el);
  const svg = d3.select(el).insert('svg', ':first-child').attr('width', W).attr('height', rows.length * gh + 24).attr('role', 'img').attr('aria-label', 'powerline 和其他分的对比');
  svg.append('g').attr('transform', 'translate(0,10)').call((g) => { [[el.dataset.ca, el.dataset.a], [el.dataset.cb, el.dataset.b]].forEach(([c, t], i) => { g.append('rect').attr('x', lw + i * 160).attr('y', -8).attr('width', 10).attr('height', 10).attr('rx', 2).style('fill', c); g.append('text').attr('class', 'rp-sub').attr('x', lw + i * 160 + 15).attr('y', 1).text(t); }); });
  const g = svg.selectAll('g.r').data(rows).join('g').attr('class', 'r').attr('transform', (d, i) => `translate(0,${24 + i * gh})`);
  const x = (d, v) => { const max = d.unit === '%' ? 100 : Math.max(d.pl, d.other) * 1.15; return Math.max(2, (W - lw - rw) * v / max); };
  g.append('text').attr('x', lw - 8).attr('y', bh + 2).attr('text-anchor', 'end').style('font-weight', 600).text((d) => d.key);
  [['pl', el.dataset.ca, 0], ['other', el.dataset.cb, bh + 4]].forEach(([k, c, y]) => {
    g.append('rect').attr('x', lw).attr('y', y).attr('height', bh).attr('rx', 3).attr('width', (d) => x(d, d[k])).style('fill', c);
    g.append('text').attr('class', 'rp-sub').attr('x', (d) => lw + x(d, d[k]) + 6).attr('y', y + bh / 2).attr('dy', '0.35em')
      .text((d) => d[k] + (d.unit === '%' ? '%' : ' ' + d.unit) + ' · ' + d[k + '_txt']);
  });
  g.on('pointermove', (ev, d) => tip.show(ev, [d.key, el.dataset.a + '：' + d.pl + (d.unit === '%' ? '%' : ' ' + d.unit) + '（' + d.pl_txt + '）', el.dataset.b + '：' + d.other + (d.unit === '%' ? '%' : ' ' + d.unit) + '（' + d.other_txt + '）'])).on('pointerleave', () => tip.hide());
});
RP.better = (r) => { const d = r.pl - r.other, tol = r.unit === '%' ? 3 : 0.15; if (Math.abs(d) < tol) return 0; return (r.good === 'low' ? -d : d) > 0 ? 1 : -1; };
RP.fmt = (r, v) => v + (r.unit === '%' ? '%' : '');
RP.leg = (el, items) => { const d = document.createElement('div'); d.className = 'rp-legend'; items.forEach(([c, t, round]) => { const s = document.createElement('span'), i = document.createElement('i'); i.style.background = c; if (round) i.style.borderRadius = '50%'; s.append(i, t); d.appendChild(s); }); el.appendChild(d); };
dash.draw('dumbbell', (el) => {
  if (!RP.ready(el, [el.dataset.source])) return;
  const rows = RP.rows(el.dataset.source), W = el.clientWidth || 340, lw = 104, pad = 22, rh = 44;
  el.replaceChildren(); const tip = RP.tip(el);
  RP.leg(el, [['var(--rp-navy)', el.dataset.a, 1], ['var(--rp-opp)', el.dataset.b, 1], ['var(--color-ok)', '更好'], ['var(--color-bad)', '更差']]);
  [[rows.filter((r) => r.unit === '%'), '%'], [rows.filter((r) => r.unit !== '%'), '每分次数']].forEach(([G, unit], gi) => {
    if (!G.length) return;
    const max = gi === 0 ? 100 : Math.ceil(d3.max(G, (r) => Math.max(r.pl, r.other)) * 1.25 * 2) / 2;
    const x = d3.scaleLinear().domain([0, max]).range([lw, W - pad]), H = G.length * rh + 26;
    const svg = d3.select(el).append('svg').attr('width', W).attr('height', H).style('display', 'block').style('margin-top', gi ? '14px' : '8px')
      .attr('role', 'img').attr('aria-label', gi === 0 ? '各项百分比：powerline 和非 powerline' : '每分失误和拦截：powerline 和非 powerline');
    const ticks = gi === 0 ? [0, 25, 50, 75, 100] : x.ticks(4);
    ticks.forEach((t) => { svg.append('line').attr('x1', x(t)).attr('x2', x(t)).attr('y1', 0).attr('y2', H - 20).style('stroke', 'var(--cds-chart-grid)');
      svg.append('text').attr('class', 'rp-sub').attr('x', x(t)).attr('y', H - 6).attr('text-anchor', 'middle').style('font-size', '10px').text(t + (gi === 0 ? '%' : '')); });
    if (gi) svg.append('text').attr('class', 'rp-sub').attr('x', lw - 8).attr('y', H - 6).attr('text-anchor', 'end').style('font-size', '10px').text('每分几次');
    const g = svg.selectAll('g.r').data(G).join('g').attr('class', 'r').attr('transform', (d, i) => `translate(0,${i * rh + 6})`);
    g.append('rect').attr('width', W).attr('height', rh).attr('y', -6).style('fill', 'transparent');
    g.append('text').attr('x', lw - 10).attr('y', 12).attr('dy', '0.35em').attr('text-anchor', 'end').style('font-weight', 600).text((d) => d.key);
    const col = (d) => ({ 1: 'var(--color-ok)', '-1': 'var(--color-bad)', 0: 'var(--cds-chart-muted)' })[RP.better(d)];
    g.append('line').attr('x1', (d) => x(d.other)).attr('x2', (d) => x(d.pl)).attr('y1', 12).attr('y2', 12).style('stroke', col).style('stroke-width', 5).style('stroke-linecap', 'round');
    g.append('circle').attr('cx', (d) => x(d.other)).attr('cy', 12).attr('r', 6).style('fill', 'var(--rp-opp)').style('stroke', 'var(--color-panel)').style('stroke-width', 2);
    g.append('circle').attr('cx', (d) => x(d.pl)).attr('cy', 12).attr('r', 7).style('fill', 'var(--rp-navy)').style('stroke', 'var(--color-panel)').style('stroke-width', 2);
    /* 数字写在点下面；两点太近就往两边推开 */
    const lab = (d, k) => { const a = x(d.pl), b = x(d.other), near = Math.abs(a - b) < 40, me = k === 'pl' ? a : b, other = k === 'pl' ? b : a;
      return near ? me + (me >= other ? 16 : -16) * (a === b ? (k === 'pl' ? 1 : -1) : 1) : me; };
    g.append('text').attr('x', (d) => lab(d, 'other')).attr('y', 31).attr('text-anchor', 'middle').attr('class', 'rp-sub').style('font-size', '11px').text((d) => RP.fmt(d, d.other));
    g.append('text').attr('x', (d) => lab(d, 'pl')).attr('y', 31).attr('text-anchor', 'middle').style('font-size', '11px').style('font-weight', 700).style('fill', 'var(--rp-navy)').text((d) => RP.fmt(d, d.pl));
    g.on('pointermove', (ev, d) => tip.show(ev, [d.key, el.dataset.a + '：' + RP.fmt(d, d.pl) + '（' + d.pl_txt + '）', el.dataset.b + '：' + RP.fmt(d, d.other) + '（' + d.other_txt + '）'])).on('pointerleave', () => tip.hide());
  });
});
dash.draw('butterfly', (el) => {
  if (!RP.ready(el, [el.dataset.source])) return;
  const rows = RP.rows(el.dataset.source), W = el.clientWidth || 340, cw = Math.min(124, Math.max(108, W * 0.3)), rh = 36, top = 26, vw = 40;
  const half = (W - cw) / 2 - vw, cx = W / 2;
  el.replaceChildren(); const tip = RP.tip(el);
  const svg = d3.select(el).append('svg').attr('width', W).attr('height', top + rows.length * rh + 4).attr('role', 'img').attr('aria-label', '横排和竖排 powerline 各项数据对比');
  svg.append('text').attr('x', cx - cw / 2 - 4).attr('y', 14).attr('text-anchor', 'end').style('font-weight', 600).style('fill', el.dataset.ca).text('← ' + el.dataset.a);
  svg.append('text').attr('x', cx + cw / 2 + 4).attr('y', 14).style('font-weight', 600).style('fill', el.dataset.cb === 'var(--rp-opp)' ? 'var(--cds-text-secondary)' : el.dataset.cb).text(el.dataset.b + ' →');
  const g = svg.selectAll('g.r').data(rows).join('g').attr('class', 'r').attr('transform', (d, i) => `translate(0,${top + i * rh})`);
  g.append('rect').attr('width', W).attr('height', rh).style('fill', (d, i) => i % 2 ? 'transparent' : 'var(--color-bg)');
  const sc = (d) => d.unit === '%' ? 100 : Math.max(d.pl, d.other) * 1.1 || 1, w = (d, v) => Math.max(v > 0 ? 2 : 0, half * v / sc(d));
  g.append('text').attr('x', cx).attr('y', rh / 2).attr('dy', '0.35em').attr('text-anchor', 'middle').style('font-weight', 600).style('font-size', '11px').text((d) => d.key);
  g.append('rect').attr('x', (d) => cx - cw / 2 - w(d, d.pl)).attr('y', 8).attr('height', rh - 16).attr('rx', 3).attr('width', (d) => w(d, d.pl)).style('fill', el.dataset.ca);
  g.append('rect').attr('x', cx + cw / 2).attr('y', 8).attr('height', rh - 16).attr('rx', 3).attr('width', (d) => w(d, d.other)).style('fill', el.dataset.cb);
  const b = (d) => RP.better(d);
  g.append('text').attr('x', (d) => cx - cw / 2 - w(d, d.pl) - 5).attr('y', rh / 2).attr('dy', '0.35em').attr('text-anchor', 'end').style('font-size', '11px')
    .style('font-weight', (d) => b(d) > 0 ? 700 : 400).style('fill', (d) => b(d) > 0 ? 'var(--color-fg)' : 'var(--cds-text-secondary)').text((d) => RP.fmt(d, d.pl));
  g.append('text').attr('x', (d) => cx + cw / 2 + w(d, d.other) + 5).attr('y', rh / 2).attr('dy', '0.35em').style('font-size', '11px')
    .style('font-weight', (d) => b(d) < 0 ? 700 : 400).style('fill', (d) => b(d) < 0 ? 'var(--color-fg)' : 'var(--cds-text-secondary)').text((d) => RP.fmt(d, d.other));
  g.on('pointermove', (ev, d) => tip.show(ev, [d.key, el.dataset.a + '：' + RP.fmt(d, d.pl) + '（' + d.pl_txt + '）', el.dataset.b + '：' + RP.fmt(d, d.other) + '（' + d.other_txt + '）'])).on('pointerleave', () => tip.hide());
});
dash.draw('pltable', (el) => {
  if (!RP.ready(el, ['players'])) return;
  const rows = RP.rows('players'), cols = [['name', '队员'], ['pts', '上场'], ['h', '横排'], ['v', '竖排'], ['pm', '±'], ['thr', '传盘'], ['catch', '接盘成功'], ['drop', '接盘失误'], ['goals', '得分'], ['ast', '助攻'], ['d', '拦截']];
  const t = document.createElement('table'); t.className = 'nb-table';
  const hr = t.createTHead().insertRow(); cols.forEach(([, h]) => { const th = document.createElement('th'); th.textContent = h; hr.appendChild(th); });
  const tb = t.createTBody();
  rows.forEach((r) => { const tr = tb.insertRow(); cols.forEach(([k]) => { const td = tr.insertCell();
    td.textContent = k === 'thr' ? (r.thr ? r.thr_ok + '/' + r.thr : '—') : k === 'pm' ? (r.pm > 0 ? '+' : '') + r.pm : (r[k] === 0 ? '·' : r[k]);
    if (k === 'pm') td.style.color = r.pm > 0 ? 'var(--color-ok)' : r.pm < 0 ? 'var(--color-bad)' : ''; }); });
  el.replaceChildren(t);
});
</script>
'''
tcss = '''
.nb-table{border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums;min-width:520px;width:100%}
.nb-table th,.nb-table td{padding:6px 8px;text-align:right;border-bottom:1px solid var(--color-border-line);white-space:nowrap}
.nb-table th:first-child,.nb-table td:first-child{text-align:left;font-weight:600}
.nb-table th{color:var(--color-fg-muted);font-weight:500;font-size:12px}
'''
d3 = open(f'{S}/vendor/d3.min.js').read()
shim = open(f'{S}/nb_shim.js').read().replace('__DATA__', json.dumps(D, ensure_ascii=False))
base = open(f'{S}/nb_base.css').read()
out = ('<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
       '<title>Nobel Powerline</title><style>' + base + tcss + '</style>\n<script>' + d3 + '</script>\n<script>' + shim + '</script>\n</head><body>\n<div id="dash-root">\n'
       + style + '\n</style>\n' + body + '\n' + scripts + '\n' + extra + '\n</div>\n<script>dash._start();</script>\n</body></html>')
open('export/Nobel_Powerline.html', 'w').write(out)
print(round(len(out) / 1e6, 2), 'MB')
