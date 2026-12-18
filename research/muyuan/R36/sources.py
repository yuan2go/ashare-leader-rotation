"""Optional local reconstructor. Never upload caches. Verify inputs.sha256 before use."""
import csv,re,hashlib,os,sys,time
from pathlib import Path
from urllib.request import urlopen
from html.parser import HTMLParser
import pandas as pd
root=Path(__file__).parent
class Parser(HTMLParser):
 def __init__(self):
  super().__init__()
  self.parts=[]
 def handle_data(self,data):
  self.parts.append(data)
def sina(dest):
 rows=[]
 for obj in csv.DictReader(open(root/'sources.csv')):
  with urlopen(obj['url'],timeout=30) as f:blob=f.read()
  html=Parser()
  html.feed(blob.decode('utf-8' if b'utf-8' in blob[:1500].lower() else 'gb18030',errors='replace'))
  text=' '.join(html.parts)
  r=re.findall(r'(\d{4}-\d\d-\d\d)\s+([\d.]+)\s*万股',text)
  r=[(obj['code'],d,x) for d,x in r if d<=obj['last']]
  assert len(r)==int(obj['count']) and r[0][1]==obj['first'],obj['code']
  rows.extend(r)
  time.sleep(1)
 data=('code,date,wan\n'+''.join(','.join(r)+'\n' for r in rows)).encode()
 if hashlib.sha256(data).hexdigest()!=(root/'inputs.sha256').read_text().split()[0]:
  raise ValueError('provider revision or format mismatch')
 with (dest/'float36.csv').open('xb') as f:f.write(data)
def collect(pro,dest):
 # Local-only staging. Per security avoids the 2000-row industry endpoint cap.
 def query(api,key,limit,**args):
  path=dest/(key+'.csv')
  if path.exists():return pd.read_csv(path,dtype=str)
  time.sleep(.65)
  d=getattr(pro,api)(**args)
  if d is None or len(d)>=limit:raise RuntimeError(key+' missing or truncated')
  if d.empty:d=pd.DataFrame(columns=args['fields'].split(','))
  d.to_csv(path,index=False)
  return d
 masters=[]
 for status in 'LDP':
  for exchange in ('SSE','SZSE','BSE'):
   masters.append(query('stock_basic',exchange+status,6000,exchange=exchange,list_status=status,fields='ts_code,list_date,delist_date,list_status'))
 universe=pd.concat(masters).dropna(subset=['ts_code'])
 if not {'L','D'}<=set(universe.list_status):raise ValueError('incomplete master')
 codes=sorted(set(universe.ts_code))
 if not {'002714.SZ','601919.SH'}<=set(codes):raise ValueError('missing targets')
 missing=[]
 for k in codes:
  n=0
  for mode in 'YN':
   f=query('index_member_all',k+'-'+mode,2000,ts_code=k,is_new=mode,fields='ts_code,l1_code,l2_code,l3_code,in_date,out_date,is_new')
   if len(f) and (not f.ts_code.eq(k).all() or f.in_date.isna().any()):raise ValueError(k)
   n+=len(f)
  if n==0:missing.append(k)
 for c in pd.read_csv(root/'sources.csv',dtype=str).code:
  k=c+('.SH' if c.startswith('6') else '.SZ')
  b=query('daily_basic',k+'-cap',5000,ts_code=k,start_date='20161212',end_date='20261210',fields='ts_code,trade_date,close,float_share,circ_mv')
  if b.empty or b.trade_date.duplicated().any() or b.circ_mv.isna().any():raise ValueError(k)
 pd.Series(missing,dtype=str).to_csv(dest/'unmapped.csv',index=False)
 print('raw only',len(codes),'unmapped',len(missing),'PIT approval=False')
if __name__=='__main__':
 mode,folder=sys.argv[1:]
 dest=Path(folder).resolve()
 if dest.is_relative_to(root.resolve()):raise ValueError('Use separate private data directory')
 dest.mkdir(exist_ok=True,parents=True)
 if mode=='sina':sina(dest)
 elif mode=='tushare':
  import tushare
  collect(tushare.pro_api(os.environ['TUSHARE_TOKEN']),dest)
 else:raise ValueError(mode)
