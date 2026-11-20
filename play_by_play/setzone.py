"""setzone.py FILE z1 z2 ...  按传盘顺序写 zone（'-' 表示不改）；写入的都标 pos_conf 低、zone_src。"""
import sys,json
f=sys.argv[1]; zs=sys.argv[2:]; d=json.load(open(f)); i=0
for P in d['possessions']:
    for x in P.get('passes',[]):
        if i<len(zs) and zs[i]!='-':
            x['zone']=zs[i]; x['pos_conf']=x.get('pos_conf') if x.get('pos_conf')=='高' else '低'; x['zone_src']='2026-11-17 Claude 按出手那一帧的码线估'
        i+=1
json.dump(d,open(f,'w'),ensure_ascii=False,indent=2); print(f,i,'passes',len(zs),'given')
