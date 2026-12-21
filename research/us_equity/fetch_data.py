"""Fetch historical public data privately into a disposable research directory.
Do not commit or upload raw market data; provider access/terms and revisions apply.
"""
import argparse,csv,io,json,time,urllib.request
from pathlib import Path
from datetime import date,timedelta
from collections import defaultdict
import yfinance as yf
from engine import SYMS,END

def write_json(path,obj):
    path.write_text(json.dumps(obj,separators=(',',':')),encoding='utf-8')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True)
    a=ap.parse_args();a.data.mkdir(parents=True,exist_ok=True);end=(date.fromisoformat(END)+timedelta(days=1)).isoformat()
    for s in SYMS:
        for attempt in range(3):
            try:
                df=yf.Ticker(s).history(start='1999-01-01',end=end,interval='1d',auto_adjust=False,actions=True,raise_errors=True,repair=False)
                if df.empty or 'Adj Close' not in df:raise ValueError('missing required quote fields')
                break
            except Exception:
                if attempt==2:raise
                time.sleep(5*(attempt+1))
        df=df.dropna(subset=['Open','Close','Adj Close'])
        groups={};div=[];splits=[]
        for dt,row in df.iterrows():
            d=dt.strftime('%Y-%m-%d');m=d[:7];day=int(d[-2:])
            if m not in groups:groups[m]=[m,float(row['Open']),[],[],[]]
            g=groups[m];g[2].append(day);g[3].append(float(row['Close']));g[4].append(float(row['Adj Close']))
            amt=float(row.get('Dividends',0))
            if amt:div.append({'ex_date':d,'amount':amt})
            split=float(row.get('Stock Splits',0))
            if split:splits.append({'date':d,'ratio':split})
        assert df.index[-1].strftime('%Y-%m-%d')==END,(s,'coverage incomplete')
        for old in a.data.glob(f'{s}_*.json'):old.unlink()
        write_json(a.data/f'{s}_0.json',{'symbol':s,'count':len(df),'source_url':f'https://finance.yahoo.com/quote/{s}/history/','dividends':div,'splits':splits,'warnings':[],'groups':list(groups.values())})
        print(s,len(df),flush=True);time.sleep(.5)
    url=f'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXKOUS&cosd=2000-01-01&coed={END}'
    with urllib.request.urlopen(url,timeout=30) as r:
        reader=csv.DictReader(io.StringIO(r.read().decode('utf-8-sig')))
        rows=[[x.get('observation_date') or x.get('DATE'),x['DEXKOUS'] or '.'] for x in reader]
    assert rows and all(x[0] for x in rows) and rows[-1][0]>=END
    for old in a.data.glob('fx_*.json'):old.unlink()
    write_json(a.data/'fx_0.json',rows)
    print('FX',len(rows),flush=True)
if __name__=='__main__':main()
