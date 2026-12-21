"""Matched-history ETF research with baseline-first comparisons and paired bootstrap."""
import argparse,hashlib,json,statistics
from pathlib import Path
from engine import *
import numpy as np

SAMPLES={
'long_2000':{'begin':'2000-02-01','names':['SPY','QQQ','SPY_QQQ_50','SPY_QQQ_70_30','SPY_QQQ_80_20','BLEND50']},
'diversification_2006':{'begin':'2006-01-01','names':['SPY','QQQ','SPY_QQQ_50','SPY_GOLD_80_20','SPY_GOLD_BOND_60_20_20','QQQ_GOLD_BOND_60_20_20','QQQ_GOLD_TLT_60_20_20','DIVERSIFIED_Q','DIVERSIFIED_Y','DIVERSIFIED_BAND','BLEND50','CORE_ROTATE_6','CORE_ROTATE_12','CORE_ROTATE_ENSEMBLE','CORE_ROTATE_ENSEMBLE_Q']},
'factors_2018':{'begin':'2018-01-01','names':['SPY','QQQ','SPMO','QUAL','MTUM','SPY_SPMO_50','CORE_FACTORS_Q','CORE_FACTORS_Y','CORE_FACTORS_BAND','CORE_FACTORS_TREND']}
}
SCENARIOS={'base':(10_000_000,.003,.22,2500000,.15),'pretax':(10_000_000,.003,0,0,0),'lowfee':(10_000_000,.0005,.22,2500000,.15),'highfee':(10_000_000,.006,.22,2500000,.15),'100m':(100_000_000,.003,.22,2500000,.15),'no_deduction':(10_000_000,.003,.22,0,.15)}
PERIODS=[('2000-02-01','2002-12-31'),('2007-01-01','2009-12-31'),('2013-01-01','2019-12-31'),('2020-01-01','2020-12-31'),('2022-01-01','2022-12-31'),('2006-01-01','2023-12-31')]
GATE={'return_edge_min_pp':.5,'return_mdd_not_worse':True,'defense_edge_min_pp':-.5,'defense_mdd_improvement_pp':10,'rolling_mdd_improvement_min_fraction':.7}
def bootstrap(paths,block=12,months=120,n=10000,seed=20261221):
    names=list(paths);last={}
    for i,(d,v) in enumerate(paths[names[0]]):last[d[:7]]=i
    idx=list(last.values());v=np.array([[1.]*len(names)]+[[paths[name][i][1] for name in names] for i in idx])
    r=np.diff(np.log(v),axis=0)
    if len(r)<months:return {'status':'INSUFFICIENT_MONTHS','months':len(r)}
    rng=np.random.default_rng(seed);starts=rng.integers(0,len(r),size=(n,months//block))
    ix=(starts[:,:,None]+np.arange(block))%len(r);z=r[ix.reshape(n,months)]
    c=np.exp(z.sum(axis=1)*12/months)-1;cum=np.cumsum(z,axis=1)
    peak=np.maximum.accumulate(np.concatenate([np.zeros((n,1,len(names))),cum],axis=1),axis=1)[:,1:,:]
    mdd=np.min(np.exp(cum-peak)-1,axis=1);out={}
    for i,name in enumerate(names):
        e=c[:,i]-c[:,0];better=mdd[:,i]>mdd[:,0]+1e-12
        out[name]={'fraction_return_gt':float(np.mean(e>0)),'fraction_drawdown_better':float(np.mean(better)),'fraction_both':float(np.mean((e>0)&better)),'median_cagr_edge':float(np.median(e)),'p05_cagr_edge':float(np.quantile(e,.05))}
    return {'status':'DESCRIPTIVE_ONLY','months':len(r),'paths':n,'block_months':block,'sample_months':months,'seed':seed,'results':out}
def stats(rows,name):
    a=[r[name]['KRW'] for r in rows];b=[r['SPY']['KRW'] for r in rows]
    return {'n':len(a),'beats':sum(x['liquidated_cagr']>y['liquidated_cagr']+1e-10 for x,y in zip(a,b)),'mdd_better':sum(x['mdd']>y['mdd']+1e-10 for x,y in zip(a,b)),'median_edge':statistics.median(x['liquidated_cagr']-y['liquidated_cagr'] for x,y in zip(a,b)),'worst_edge':min(x['liquidated_cagr']-y['liquidated_cagr'] for x,y in zip(a,b))}
def gates(full,roll):
    out={};b=full['SPY']['KRW']
    for n,z in full.items():
        v=z['KRW'];edge=(v['liquidated_cagr']-b['liquidated_cagr'])*100;mdd=(v['mdd']-b['mdd'])*100
        r=roll.get(n);p=r['mdd_better']/r['n'] if r else None
        out[n]={'cagr_edge_pp':edge,'mdd_improvement_pp':mdd,'return_screen':edge>=.5 and mdd>=0,'defense_screen':edge>=-.5 and mdd>=10 and p is not None and p>=.7,'rolling_mdd_better_fraction':p,'status':'RESEARCH_ONLY'}
    return out

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--quick',action='store_true')
    args=ap.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    C,O,A,DV,M,dates,fx=load_data(args.data);sch=schedule(C,O,A,dates)
    out={'end':END,'method':'monthly first-open, prior-close signals; tax illustration, not advice; no market data in Git','gate_definition':GATE,'dividend_checks':dividend_checks(C,A,DV),'data_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(args.data.glob('*.json'))},'research':{}}
    for key,sample in SAMPLES.items():
        begin=sample['begin'];names=sample['names'];res={'begin':begin,'scenarios':{},'periods':{},'rolling':{}}
        out['research'][key]=res
        def one(n,a,b,code):
            capital,fee,rate,ded,wht=SCENARIOS[code]
            return sim4(n,a,b,capital,C,O,A,DV,dates,fx,sch,fee,rate,ded,wht)
        for code in (('base','pretax') if args.quick else SCENARIOS):
            res['scenarios'][code]={};paths={}
            for n in names:
                r,k,u=one(n,begin,END,code);res['scenarios'][code][n]=r
                if code=='pretax':paths[n]=u
            if code=='pretax':res['bootstrap']=bootstrap(paths,n=1000 if args.quick else 10000)
        if not args.quick:
            for a,b in PERIODS:
                if a<begin:continue
                res['periods'][f'{a}_{b}']={n:one(n,a,b,'base')[0] for n in names}
            first=int(begin[:4])+(1 if begin[5:]!='01-01' else 0)
            for y in (5,10,15):
                ws=[]
                for start in range(first,2027-y):
                    if start+y-1>=2026:continue
                    ws.append({n:one(n,f'{start}-01-01',f'{start+y-1}-12-31','base')[0] for n in names})
                if ws:res['rolling'][str(y)]={n:stats(ws,n) for n in names}
        res['screens']=gates(res['scenarios']['base'],res['rolling'].get('10',{}))
        print(key,'completed',flush=True)
    f=args.output/'results.json';f.write_text(json.dumps(out,indent=2),encoding='utf-8')
    lines=['# US equity research results','Historical scenario only; not an investment recommendation.','']
    for key,r in out['research'].items():
        lines.extend([f'## {key} — {r["begin"]} to {END}','','| Strategy | KRW after-tax CAGR | KRW MDD | USD pretax CAGR | 10y beat | 10y MDD better | Screen |','|---|---:|---:|---:|---:|---:|---|'])
        for n,v in r['scenarios']['base'].items():
            pre=r['scenarios']['pretax'][n]['USD'];roll=r['rolling'].get('10',{}).get(n);g=r['screens'][n]
            lines.append(f'| {n} | {v["KRW"]["liquidated_cagr"]:.2%} | {v["KRW"]["mdd"]:.2%} | {pre["liquidated_cagr"]:.2%} | {str(roll["beats"])+"/"+str(roll["n"]) if roll else "-"} | {str(roll["mdd_better"])+"/"+str(roll["n"]) if roll else "-"} | {"RETURN" if g["return_screen"] else "DEFENSE" if g["defense_screen"] else "-"} |')
        lines.append('')
    lines.extend(['Screens are descriptive, not a strategy approval. Periods overlap, historical data was already seen, and 2006/2018 starts omit the dot-com crash.','Tax scenario assumes US dividend withholding 15%, Korean annual realized gains netting at 22% and KRW 2.5m annual deduction. Historical law, settlement FX, other accounts, actual distributions, integer shares and currency conversion fees differ.'])
    (args.output/'summary.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(f,flush=True)
if __name__=='__main__':main()
