"""Diagnostic only. Re-fit L1 and L2 rules on three original kernels, holding out the fourth."""
import sys,csv
from pathlib import Path
from statistics import fmean
from collections import defaultdict

def run(base,dst):
 base=Path(base);dst=Path(dst)
 order=[(p,q) for p in (0,32,128,148,256,1024) for q in ('LRU','MFU')]
 chosen=(148,'MFU');control=(1024,'LRU')
 old={};new={}
 for name in ('historical.csv','new.csv'):
  with (base/name).open(encoding='utf-8-sig')as f:
   for r in csv.DictReader(f):
    if r['stage']not in ('training','V2','V7') or int(r['seed'])not in (2202,1234567,314159265):continue
    bag=old if r['stage']=='training' else new
    sample=bag.setdefault(r['program'],defaultdict(list))
    for q in ('LRU','MFU'):
     v=.209934+(.61321*int(r['M1'])+100*int(r['M2_'+q]))/int(r['N1'])
     sample[int(r['threshold']),q].append(v)
 assert len(old)==8 and len(new)==60
 def score(a,c):return fmean(fmean(g[c]) for g in a.values())
 def tag(t):return str(t[0])+'/'+t[1]
 def sub(a,who,keep):return {n:g for n,g in a.items() if (n.rsplit('-',1)[0]==who)==keep}
 results=[]
 for k in sorted({s.rsplit('-',1)[0] for s in old}):
  train=sub(old,k,False);test=sub(old,k,True)
  assert len(train)==6 and len(test)==2
  rank=sorted(order,key=lambda c:score(train,c));best=rank[0]
  gap=(score(train,chosen)-score(train,best))*1000
  b=score(test,control);v=score(test,best)
  results.append(dict(held_out=k,selected=tag(best),ties=' '.join(tag(c)for c in rank if abs(score(train,c)-score(train,best))<1e-14),gap_ps=gap,
    fit_ns=score(train,best),held_ns=v,lru_ns=b,held_gain_pct=100*(1-v/b),frozen_ns=score(test,chosen)))
 dst.mkdir(exist_ok=True,parents=True)
 def save(n,x):
  with (dst/n).open('w',encoding='utf8',newline='')as f:
   w=csv.DictWriter(f,list(x[0]));w.writeheader();w.writerows(x)
 save('refit.csv',results)
 save('sensitivity.csv',[dict(pair=tag(c),original8_ns=score(old,c),new60_ns=score(new,c),new60_vs_lru_pct=100*(1-score(new,c)/score(new,control)))for c in order])
 assert min(order,key=lambda c:score(old,c))==chosen
 print('4 diagnostic refits. Held-out mean',fmean(r['held_ns'] for r in results))
if __name__=='__main__':run(*sys.argv[1:])

