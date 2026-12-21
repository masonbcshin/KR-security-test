"""US ETF daily research engine; historical scenarios, not trading advice.
No brokerage access. Only split-adjusted raw prices, dividend events and FX proxy.
"""
from pathlib import Path
from collections import defaultdict
from datetime import date
import csv,json,math,statistics,bisect
END="2026-11-30"
SYMS=("SPY","QQQ","BIL","SPMO","QUAL","MTUM","DIA","GLD","IEF","TLT","VTV")
SPECS4={
 'SPY':({'SPY':1},'H'),'QQQ':({'QQQ':1},'H'),'VTV':({'VTV':1},'H'),'GLD':({'GLD':1},'H'),'IEF':({'IEF':1},'H'),'TLT':({'TLT':1},'H'),
 'SPY_QQQ_50':({'SPY':.5,'QQQ':.5},'Q'),
 'SPY_GOLD_80_20':({'SPY':.8,'GLD':.2},'Q'),
 'SPY_GOLD_BOND_60_20_20':({'SPY':.6,'GLD':.2,'IEF':.2},'Q'),
 'QQQ_GOLD_BOND_60_20_20':({'QQQ':.6,'GLD':.2,'IEF':.2},'Q'),
 'QQQ_GOLD_TLT_60_20_20':({'QQQ':.6,'GLD':.2,'TLT':.2},'Q'),
 'DIVERSIFIED_Q':({'SPY':.4,'QQQ':.3,'GLD':.15,'IEF':.15},'Q'),
 'DIVERSIFIED_Y':({'SPY':.4,'QQQ':.3,'GLD':.15,'IEF':.15},'Y'),
 'DIVERSIFIED_BAND':({'SPY':.4,'QQQ':.3,'GLD':.15,'IEF':.15},'B'),
 'BLEND50':({'SPY':.5},'TREND'),
 'CORE_ROTATE_6':({'SPY':.5},'ROT6'),
 'CORE_ROTATE_12':({'SPY':.5},'ROT12'),
 'CORE_ROTATE_ENSEMBLE':({'SPY':.5},'ROT612'),
 'CORE_ROTATE_ENSEMBLE_Q':({'SPY':.5},'ROT612Q'),
}

SPECS4.update({
 'SPY_QQQ_70_30':({'SPY':.7,'QQQ':.3},'Q'),
 'SPY_QQQ_80_20':({'SPY':.8,'QQQ':.2},'Q'),
 'SPMO':({'SPMO':1},'H'),'QUAL':({'QUAL':1},'H'),'MTUM':({'MTUM':1},'H'),
 'SPY_SPMO_50':({'SPY':.5,'SPMO':.5},'Q'),
 'CORE_FACTORS_Q':({'SPY':.5,'SPMO':.25,'QUAL':.25},'Q'),
 'CORE_FACTORS_Y':({'SPY':.5,'SPMO':.25,'QUAL':.25},'Y'),
 'CORE_FACTORS_BAND':({'SPY':.5,'SPMO':.25,'QUAL':.25},'B'),
 'CORE_FACTORS_TREND':({'SPY':.5},'FACTOR_TREND'),
})
def load_data(root):
    root=Path(root);C={};O={};A={};DV={};M={}
    for s in SYMS:
        files=sorted(root.glob(f"{s}_*.json"),key=lambda p:int(p.stem.rsplit("_",1)[1]))
        if not files: raise ValueError(f"missing {s} data")
        c={};o={};a={};dv={};meta={}
        for f in files:
            q=json.loads(f.read_text())
            if 'count' in q:
                meta={k:q.get(k) for k in ('symbol','count','source_url','warnings','splits')}
                for e in q.get('dividends',[]):dv[e['ex_date']]=dv.get(e['ex_date'],0)+e['amount']
            for m,op,days,cl,adj in q['groups']:
                assert len(days)==len(cl)==len(adj)
                o.setdefault(m,(f"{m}-{days[0]:02d}",op))
                for i,d in enumerate(days):
                    dt=f"{m}-{d:02d}"
                    assert dt not in c and min(cl[i],adj[i],op)>0
                    c[dt]=cl[i];a[dt]=adj[i]
        assert len(c)==meta['count'] and max(c)==END,(s,len(c),meta.get('count'),max(c))
        C[s]=c;O[s]=o;A[s]=a;DV[s]=dv;M[s]=meta
    dates=sorted(C['SPY']);fxrows=[]
    for f in sorted(root.glob('fx_*.json'),key=lambda p:int(p.stem.split('_')[-1])):
        fxrows+=json.loads(f.read_text())
    assert fxrows and len({x[0] for x in fxrows})==len(fxrows)
    obs={dt:float(x) for dt,x in fxrows if x not in ('.','',None)}
    assert obs and min(obs)<='2000-02-01' and max(obs)>=END and min(obs.values())>0
    ks=sorted(obs);fx={d:obs[ks[bisect.bisect_right(ks,d)-1]] for d in dates if d>=ks[0]}
    for s in SYMS:
        assert set(C[s])==set(d for d in dates if min(C[s])<=d<=END),(s,'calendar mismatch')
    return C,O,A,DV,M,dates,fx

def stat_path(path,initial=1.):
    vs=[initial]+[v for _,v in path];peak=initial;dd=0.
    for v in vs[1:]:peak=max(peak,v);dd=min(dd,v/peak-1)
    years=max((date.fromisoformat(path[-1][0])-date.fromisoformat(path[0][0])).days/365.2425,1/252)
    rr=[b/a-1 for a,b in zip(vs,vs[1:])]
    sd=statistics.stdev(rr)
    return {'cagr':(vs[-1]/initial)**(1/years)-1,'mdd':dd,'end_multiple':vs[-1]/initial,'annual_vol':sd*math.sqrt(252),'sharpe_zero_rf':statistics.mean(rr)/sd*math.sqrt(252) if sd else 0}

def dividend_checks(C,A,DV):
    res={}
    for s in DV:
        dates=sorted(C[s]);idx={d:i for i,d in enumerate(dates)};errors=[]
        for d,amt in DV[s].items():
            if not idx.get(d):continue
            prev=dates[idx[d]-1]
            implied=C[s][prev]*(1-(A[s][prev]/C[s][prev])/(A[s][d]/C[s][d]))
            errors.append(abs(amt-implied))
        res[s]={'events':len(errors),'max_abs_error_usd':max(errors,default=0)}
        # Catch unnormalized split/dividend data; small rounding noise tolerated.
        assert res[s]['max_abs_error_usd']<.05,(s,res[s])
    return res

def schedule(C,O,A,dates):
    last={d[:7]:d for d in dates};months=sorted(last);out={}
    for i,m in enumerate(months):
        if i<12 or m<'2000-02':continue
        md=last[months[i-1]]
        cash='BIL' if md in C['BIL'] and m in O['BIL'] else 'CASH'
        prior=[A['SPY'][last[k]] for k in months[i-12:i]]
        risk=sum(prior[-1]>sum(prior[-n:])/n for n in (8,10,12))/3
        data={'TREND':{'SPY':.5+.5*risk,cash:.5*(1-risk)}}
        if m>='2018-01':data['FACTOR_TREND']={'SPY':.5,'SPMO':.25*risk,'QUAL':.25*risk,cash:.5*(1-risk)}
        if m>='2006-01':
            for key,look in [('ROT6',(6,)),('ROT12',(12,)),('ROT612',(6,12))]:
                scores={}
                for s in ('QQQ','VTV','GLD','IEF'):
                    vals=[A[s][md]/A[s][last[months[i-1-n]]]-1 for n in look]
                    scores[s]=sum(vals)/len(vals)
                winners=sorted(scores,key=lambda s:(-scores[s],s))[:2]
                w={'SPY':.5}
                for s in winners:
                    asset=s if scores[s]>0 else cash
                    w[asset]=w.get(asset,0)+.25
                data[key]=w
            data['ROT612Q']=data['ROT612']
        out[O['SPY'][m][0]]=data
    return out

def sim4(name,begin,end,capital,C,O,A,DV,dates,fx,sch,fee=.003,rate=.22,deduct=2500000,wht=.15):
    ds=[d for d in dates if begin<=d<=end];begin,end=ds[0],ds[-1]
    assert O['SPY'][begin[:7]][0]==begin
    mix,period=SPECS4[name]
    pos={};basis={};cash=capital/fx[begin];gains=defaultdict(float);pending={}
    paid=0.;divtax=0.;path=[];usd=[];trades=[];annual_trade=0.;rebalances=0;cost=0;gross_traded=0
    last_may={d[:4]:d for d in dates if d[5:7]=='05'};last_year={d[:4]:d for d in dates if d[5:7]=='12'}
    def sell(s,q,p,d):
        nonlocal cash,cost,gross_traded
        if q<=1e-12:return
        q=min(q,pos[s]);partial=basis[s]*q/pos[s]
        cash+=q*p*(1-fee);cost+=q*p*fee*fx[d];gross_traded+=q*p
        gains[d[:4]]+=q*p*(1-fee)*fx[d]-partial;pos[s]-=q;basis[s]-=partial
        if pos[s]<1e-10:pos.pop(s);basis.pop(s)
    def buy(s,q,p,d):
        nonlocal cash,cost,gross_traded
        if q<=1e-12:return
        v=q*p*(1+fee);cash-=v;cost+=q*p*fee*fx[d];gross_traded+=q*p
        pos[s]=pos.get(s,0)+q;basis[s]=basis.get(s,0)+v*fx[d]
    for d in ds:
        gross_traded=0.
        # same-day close, pre-trade NAV approximation for turnover denominator
        turn_base=cash+sum(q*C[s][d] for s,q in pos.items())
        y=d[:4];m=d[:7];first=O['SPY'][m][0]==d
        for s,q in pos.items():
            div=q*DV[s].get(d,0);cash+=div*(1-wht);divtax+=div*wht*fx[d]
        if first:
            def op(s):
                assert O[s][m][0]==d,(s,d,O[s][m][0])
                return O[s][m][1]
            prev={s:q*op(s) for s,q in pos.items()};nav=cash+sum(prev.values())
            target=mix.copy();rebalance=not path or (period=='Q' and int(m[5:]) in (1,4,7,10)) or (period=='Y' and m[5:]=='01')
            if period=='B' and max(abs(prev.get(s,0)/nav-w) for s,w in mix.items())>=.05:rebalance=True
            if period in ('TREND','ROT6','ROT12','ROT612','ROT612Q','FACTOR_TREND'):
                target=sch[d][period].copy()
                rebalance=(not path or period!='ROT612Q' or int(m[5:]) in (1,4,7,10))
            if rebalance:
                target={s:w for s,w in target.items() if w>1e-12}
                assert abs(sum(target.values())-1)<1e-9
                syms=sorted((set(prev)|set(target))-{'CASH'});after=nav
                for _ in range(30):
                    new=nav-fee*sum(abs(after*target.get(s,0)-prev.get(s,0)) for s in syms)
                    if abs(new-after)<1e-8:after=new;break
                    after=new
                change={s:after*target.get(s,0)-prev.get(s,0) for s in syms}
                for s,v in change.items():
                    if v<-1e-8:sell(s,-v/op(s),op(s),d)
                for s,v in change.items():
                    if v>1e-8:buy(s,v/op(s),op(s),d)
                rebalances+=1
                trades.append({'date':d,'target':target,'gross':sum(abs(v) for v in change.values())/nav})
            elif cash>1e-8 and period not in ('ROT612Q',): # fixed mixes reinvest distributed cash; quarterly tactical preserves intentional cash.
                prevsum=sum(prev.values())
                for s,v in prev.items():buy(s,(nav-prevsum)*v/prevsum/(1+fee)/op(s),op(s),d)
            assert cash>=-1e-6,(name,d,cash)
            if abs(cash)<1e-7:cash=0.
        if last_may.get(y)==d:
            liability=pending.pop(str(int(y)-1),0);need=max(0,liability/fx[d]-cash)
            if need>1e-7:
                v=sum(q*C[s][d] for s,q in pos.items());frac=need/(v*(1-fee));assert frac<1
                for s,q in list(pos.items()):sell(s,q*frac,C[s][d],d)
            cash-=liability/fx[d];paid+=liability
            if abs(cash)<1e-7:cash=0
        if last_year.get(y)==d and d!=end:pending[y]=rate*max(0,gains[y]-deduct)
        annual_trade+=gross_traded/turn_base if turn_base>0 else 0
        gross=(cash+sum(q*C[s][d] for s,q in pos.items()))*fx[d]
        current=0 if y in pending else rate*max(0,gains[y]-deduct)
        net=gross-sum(pending.values())-current;assert net>0
        path.append((d,net/capital));usd.append((d,net/capital*fx[begin]/fx[d]))
    endgross=(cash+sum(q*C[s][end]*(1-fee) for s,q in pos.items()))*fx[end]
    exit_gain=sum(q*C[s][end]*(1-fee)*fx[end]-basis[s] for s,q in pos.items())
    final_tax=rate*max(0,gains[end[:4]]+exit_gain-deduct);terminal=endgross-sum(pending.values())-final_tax
    years=(date.fromisoformat(end)-date.fromisoformat(begin)).days/365.2425
    k=stat_path(path);u=stat_path(usd);k['liquidated_cagr']=(terminal/capital)**(1/years)-1
    u['liquidated_cagr']=(terminal/capital*fx[begin]/fx[end])**(1/years)-1
    return {'KRW':k,'USD':u,'end_krw':terminal,'tax_paid':paid,'tax_outstanding':sum(pending.values()),'tax_terminal':final_tax,'div_tax':divtax,'trade_cost_krw':cost,'gross_trade_turnover':annual_trade/years,'rebalances':rebalances,'begin':begin,'end':end},path,usd
