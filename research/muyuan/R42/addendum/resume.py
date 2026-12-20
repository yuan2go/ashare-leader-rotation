"""Disk boundary test and reproducible resume in a NEW process. Snapshots are private."""
from common import *
import hashlib,gzip
from dataclasses import fields
from types import SimpleNamespace
RULES=('H','A','B','D1','A0','B0')
root=Path('prior42/state_r42')
def h(b):return hashlib.sha256(b).hexdigest()
def enc(x,allow=False):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=allow,
                      default=lambda y:y.item()).encode()
def require(ok):
    if not ok:raise ValueError('incompatible checkpoint or inconsistent continuation')
def source():
    # Bind to this research input version, not a portable production feed.
    manifest=(base/'inputs.sha256').read_bytes()
    for line in manifest.decode().splitlines():
        digest,path=line.split()
        require(h(Path(path).read_bytes())==digest)
    return h(manifest+b''.join((base/f).read_bytes() for f in
             ['signals.csv.gz','book.py','signals.py'])+enc(cal.tolist()))
def pack(m,r,s,version):
    require(s.lastDay>=m.start and s.lastDay<m.stop)
    body=dict(v=1,id=version,code=m.k,rule=r,case='base',at=cal[s.lastDay],state=asdict(s))
    return dict(body=body,checksum=h(enc(body)))
def restore(x,k,r,i,version):
    b=x['body'];require(x['checksum']==h(enc(b)))
    require((b['v'],b['id'],b['code'],b['rule'],b['case'],b['at'])==(1,version,k,r,'base',cal[i-1]))
    require(set(b['state'])=={f.name for f in fields(State)})
    s=State(**b['state'])
    require(s.lastDay==i-1 and s.cash>=-.001 and s.shares>=0 and s.prev>0)
    require(0<=s.order or s.order==-1)
    require(not (s.order>=0 and s.sale>=0) and (s.buy<0 or s.sale>=0))
    require(abs(s.cash+s.shares*s.lastClose-s.prev)<1e-5)
    return s

def payload(sl):
    # Peer lotChange is undefined (NaN) and is used only in this internal digest.
    return h(enc(sl,True))
def filename(k,r):return root/(k+'-'+r+'.json.gz')
def produce(m,r,ver):
    z=replay(m,r)
    whole=z[1:]
    a,b=m.start,m.stop
    stops={b}
    for row in whole[0]:
        i=cal.get_loc(row[0])
        if (i+1==b or cal[i][:7]!=cal[i+1][:7] or row[8] or row[9] or row[10]
            or row[11]==i or row[17] or row[0] in ('2025-08-29','2026-07-30')):
            stops.add(i+1)
    s=State();rows=[];merged=[[],[],[],[]]
    for end in sorted(stops):
        t=replay(m,r,state=s,start=a,stop=end)
        for chunk,ls in zip(t[1:],merged):ls.extend(chunk)
        rows.append([a,end,pack(m,r,s,ver),payload(t[1:])])
        a=end
    require(payload(merged)==payload(whole) and asdict(s)==asdict(z[0]))
    f=filename(m.k,r);tmp=f.with_suffix('.tmp')
    tmp.write_bytes(gzip.compress(enc(rows),mtime=0));os.replace(tmp,f)
    return len(rows)
def window(m,a,b):
    # Isolate the sealed past and future. Only market-day numbers still reference the full calendar.
    return SimpleNamespace(k=m.k,real=m.real,start=m.start,stop=b,
        days=m.days[:b],date=lambda i:m.days[i] if 0<=i<b else '',
        quotes={i:m.quotes[i] for i in range(a,b) if i in m.quotes},
        hot={i:m.hot[i] for i in range(a,b) if i in m.hot})
def consume(m,r,ver):
    records=json.loads(gzip.decompress(filename(m.k,r).read_bytes()))
    x=None;counts=Counter();begin=m.start
    digest=hashlib.sha256()
    for a,b,next_x,want in records:
        require(a==begin and a<b<=m.stop)
        s=State() if x is None else restore(x,m.k,r,a,ver)
        if x is not None:
            counts['pending']+=s.order>=0
            counts['short']+=s.sale>=0
            counts['rebuy']+=s.buy>=0
            counts['detect']+=s.first>=0 and 0<a-s.first<=3 and not s.second
            counts['year']+=cal[a][:4]!=cal[a-1][:4]
        t=replay(window(m,a,b),r,state=s,start=a,stop=b)
        require(payload(t[1:])==want and pack(m,r,s,ver)==next_x)
        digest.update((want+next_x['checksum']).encode())
        begin=b;x=next_x
    require(begin==m.stop)
    return [m.k,r,len(records)-1,*[counts[n] for n in ['year','pending','short','rebuy','detect']],
            s.prev,s.shares,s.cash,int(s.sale>=0),digest.hexdigest()]
def negative(m,ver):
    t=replay(m,'B',stop=cal.get_loc(CUT))[0]
    x=pack(m,'B',t,ver)
    require(t.sale>=0)
    i=cal.get_loc(CUT)
    bad=json.loads(enc(x));bad['body']['state']['cash']+=1
    for args in [(x,MY,'A',i,ver),(x,MY,'B',i+1,ver),(x,MY,'B',i,ver+'x'),
                 (x,'000630','B',i,ver),(bad,MY,'B',i,ver)]:
        try: restore(*args)
        except ValueError:continue
        raise AssertionError('bad state was accepted')
    # Year-end close queues a D1 condition, no trading day quote at its due open.
    k=cal.get_loc('2024-12-31')
    y=copy(m);y.hot={k:SimpleNamespace(F=True)}
    y.quotes={j:m.quotes[j] for j in range(k,k+5) if j!=k+2}
    y.start=k;y.stop=k+5
    a=replay(y,'D1',stop=k+1)[0];require(a.first==k and a.delay==1)
    b=restore(pack(y,'D1',a,ver),MY,'D1',k+1,ver)
    b=replay(y,'D1',state=b,start=k+1,stop=k+3)[0];require(b.order==k+2)
    c=restore(pack(y,'D1',b,ver),MY,'D1',k+3,ver)
    s=replay(y,'D1',state=c,start=k+3)
    require(s[2][0][0]==cal[k+3] and s[2][0][1]=='sell')
def main():
    ver=source()
    if sys.argv[1]=='save':root.mkdir(exist_ok=True,parents=True)
    else:require(sys.argv[1]=='check')
    stats=[]
    for k in sorted(U):
        m=Market(k)
        if k==MY:negative(m,ver)
        for r in RULES:
            stats.append((produce if sys.argv[1]=='save' else consume)(m,r,ver))
    if sys.argv[1]=='save':print('written',sum(stats),'records')
    else:
        d=table(stats,'code rule restores year queuedSell soldOpen queuedBuy confirming closing shares cash unresolved digest','recovery.csv')
        ref=read(base/'performance.csv')
        a=d.merge(ref[(ref['case']=='base')&(ref.win=='history')],on=['code','rule'],validate='1:1')
        for x,y in [('closing_x','closing_y'),('cash_x','cash_y'),('shares','units'),('unresolved','waiting')]:
            np.testing.assert_allclose(a[x],a[y],rtol=1e-9,atol=1e-6)
        print('exact restored paths',len(a),d.iloc[:,2:8].sum().to_dict())
if __name__=='__main__':main()
