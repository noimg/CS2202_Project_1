"""Summarize a predeclared cohort. Standard library, Python 3.10+."""
import random,math,csv,sys
from statistics import fmean,median
from pathlib import Path
from collections import defaultdict,Counter
def rows(p):
 with p.open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def save(p,records):
 with p.open('w',newline='',encoding='utf8')as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
def compare(src,out):
 out.mkdir(parents=True,exist_ok=True)
 jobs=defaultdict(list)
 for f in src:
  for r in rows(f):jobs[r['stage'],r['program']].append(r)
 data=[]
 for (s,n),z in jobs.items():
  def group(p,extra=False):
   keys=[2202,1234567,314159265] if not extra else [424242,987654321,20261218]
   if p in (0,1024):keys=keys[:1]
   g=[a for a in z if int(a['threshold'])==p and int(a['seed'])in keys]
   assert len(g)==len(keys) and sorted(int(a['seed'])for a in g)==sorted(keys)
   return g
  def time(p,q='MFU',extra=False,ram=100):
   return fmean(.209934+(.61321*int(t['M1'])+ram*int(t['M2_'+q]))/int(t['N1']) for t in group(p,extra))
  assert len(z)==17 and len({t['N1'] for t in z})==1
  c=time(148);b=time(1024,'LRU')
  d=dict(stage=s,program=n,kernel=n.rsplit('-',1)[0],N1=int(z[0]['N1']),design=c,lru=b,
         delta_ps=(b-c)*1000,gain_pct=(1-c/b)*100,extra=time(148,extra=True),bip_lru=time(148,'LRU'),lru_mfu=time(1024),
         m1=fmean(int(t['M1'])for t in group(148)),m2=fmean(int(t['M2_MFU'])for t in group(148)),
         lru_m1=int(group(1024)[0]['M1']),lru_m2=int(group(1024)[0]['M2_LRU']))
  for p in [0,32,128,148,256,1024]:d['p'+str(p)]=time(p)
  for ram in (50,150):
   d['d'+str(ram)]=time(148,ram=ram);d['l'+str(ram)]=time(1024,'LRU',ram=ram)
  data.append(d)
 save(out/'programs.csv',data)
 def gain(t,a='design',b='lru'):return (1-math.fsum(r[a]for r in t)/math.fsum(r[b]for r in t))*100
 aggs=[];boot=[];omits=[]
 def summary(label,t,infer=False):
  assert t
  ks=sorted({r['kernel'] for r in t})
  z={k:fmean(r[k]for r in t)for k in ['design','lru','extra','bip_lru','lru_mfu','p0','p32','p128','p148','p256','p1024']}
  w=sum(r['delta_ps']>1e-10 for r in t);l=sum(r['delta_ps'] < -1e-10 for r in t)
  item=dict(group=label,count=len(t),kernels=len(ks),wins=w,ties=len(t)-w-l,losses=l,
      gain_pct=gain(t),median_pct=median(r['gain_pct'] for r in t),extra_pct=gain(t,'extra'),
      gain50=gain(t,'d50','l50'),gain150=gain(t,'d150','l150'),
      weighted_pct=100*(1-sum(r['design']*r['N1']for r in t)/sum(r['lru']*r['N1']for r in t)),
      worst=min(r['gain_pct']for r in t),best=max(r['gain_pct']for r in t),**z)
  aggs.append(item)
  if not infer:return
  # Resample entire kernel clusters, carrying both scales and all seeds together.
  for ref in ['lru','bip_lru','lru_mfu','p32','p128','p256']:
   clusters=[(math.fsum(r['design']for r in t if r['kernel']==k),math.fsum(r[ref]for r in t if r['kernel']==k))for k in ks]
   gen=random.Random(2202);tmp=[]
   for _ in range(20000):
    sample=gen.choices(clusters,k=len(ks))
    tmp.append(100*(1-sum(v[0]for v in sample)/sum(v[1]for v in sample)))
   tmp.sort()
   def quant(p):
    i=p*(len(tmp)-1);j=int(i)
    return tmp[j]+(tmp[j+1]-tmp[j])*(i-j)
   omit=[]
   for k in ks:
    a=gain([r for r in t if r['kernel']!=k],'design',ref)
    omit.append(a);omits.append(dict(group=label,ref=ref,omitted=k,gain_pct=a))
   boot.append(dict(group=label,ref=ref,gain_pct=gain(t,'design',ref),lo=quant(.025),hi=quant(.975),omit_min=min(omit),omit_max=max(omit),positive=sum(a>0 for a in omit),kernels=len(ks)))
 for s in dict.fromkeys(r['stage']for r in data):
  summary(s,[r for r in data if r['stage']==s])
 other=[r for r in data if r['stage']not in ('V2','V7','training','stride')]
 if other:
  assert len(other)==440
  summary('historical440',other,True)
  summary('historical-no-deriche',[r for r in other if r['kernel']!='deriche'])
 fresh=[r for r in data if r['stage'] in ('V2','V7')]
 if fresh:
  assert len(fresh)==60 and set(Counter(r['kernel']for r in fresh).values())=={2}
  summary('new60',fresh,True)
  names={'gemm','atax','jacobi-2d','nussinov'}
  summary('original4',[r for r in fresh if r['kernel']in names])
  summary('other26',[r for r in fresh if r['kernel']not in names],True)
  for k in sorted({r['kernel']for r in fresh}):summary('kernel:'+k,[r for r in fresh if r['kernel']==k])
 save(out/'summary.csv',aggs);save(out/'uncertainty.csv',boot);save(out/'omit.csv',omits)
 for r in aggs:
  if not r['group'].startswith('kernel:'):print('%s  %d/%d/%d  %.5f%%   %.6f vs %.6f'%(r['group'],r['wins'],r['ties'],r['losses'],r['gain_pct'],r['design'],r['lru']))
if __name__=='__main__':
 compare([Path(p)for p in sys.argv[2:]],Path(sys.argv[1]))

