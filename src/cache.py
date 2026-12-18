"""LRU/write-allocate, noninclusive data hierarchy; no dirty traffic or overlap."""
from collections import OrderedDict, Counter
import argparse,json,re
class Cache:
    def __init__(self,S,E,B):
        if any(x<=0 for x in (S,E,B)) or S&(S-1) or B&(B-1): raise ValueError('S,B must be positive powers of two; E positive')
        self.S,self.E,self.B=S,E,B
        self.sets=[OrderedDict() for _ in range(S)]; self.shadow=OrderedDict(); self.seen=set(); self.stats=Counter()
    def access(self,address):
        block=address//self.B; bucket=self.sets[block%self.S]
        hit=block in bucket; shadowhit=block in self.shadow
        self.stats['accesses']+=1
        if hit: self.stats['hits']+=1; bucket.move_to_end(block)
        else:
            self.stats['misses']+=1
            self.stats['compulsory' if block not in self.seen else 'conflict' if shadowhit else 'capacity']+=1
            if len(bucket)==self.E: bucket.popitem(last=False); self.stats['evictions']+=1
            bucket[block]=None
        self.seen.add(block)
        self.shadow[block]=None; self.shadow.move_to_end(block)
        if len(self.shadow)>self.S*self.E: self.shadow.popitem(last=False)
        return hit
    def result(self):
        return {k:self.stats[k] for k in ['accesses','hits','misses','evictions','compulsory','capacity','conflict']}
def records(lines):
    pattern=re.compile(r'^\s*([ILSM])\s+([0-9a-fA-F]+),(\d+)\s*$')
    for line in lines:
        m=pattern.match(line)
        if not m:
            if line.strip(): raise ValueError('Invalid trace line: '+line[:100])
            continue
        op,addr,size=m.groups(); a=int(addr,16); n=int(size)
        if n<=0 or a+n>2**64: raise ValueError('Invalid address/size')
        yield op,a,n

def simulate(rows,l1,l2=None,mode='cachelab',prefetch=False):
    if l2 and l1.B!=l2.B: raise ValueError('Equal line size required for this hierarchy')
    traffic=Counter()
    for op,addr,size in rows:
        if op=='I': continue
        for _ in range(2 if op=='M' else 1):
            blocks=[addr] if mode=='cachelab' else range(addr//l1.B*l1.B,(addr+size-1)//l1.B*l1.B+1,l1.B)
            for a in blocks:
                hit=l1.access(a)
                if not hit:
                    if l2 is None or not l2.access(a): traffic['memory_demand']+=1
                    if prefetch:
                        # Ideal immediate next-line prefetch; traffic counted separately.
                        p=(a//l1.B+1)*l1.B
                        traffic['prefetch_requests']+=1
                        if l2 is None or not l2.access(p): traffic['memory_prefetch']+=1
                        # Prefetch affects cache and shadow but never demand totals.
                        before=l1.stats.copy(); l1.access(p); l1.stats=before
    return {'l1':l1.result(),'l2':l2.result() if l2 else None,'traffic':dict(traffic)}
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('-s',type=int,required=True);p.add_argument('-E',type=int,required=True);p.add_argument('-b',type=int,required=True);p.add_argument('-t',required=True);p.add_argument('--mode',choices=['cachelab','split'],default='cachelab');p.add_argument('--l2',nargs=3,type=int,metavar=('S','E','B'));p.add_argument('--prefetch',action='store_true');p.add_argument('--json',action='store_true');a=p.parse_args()
    if not (0<=a.s<=20 and 0<=a.b<=63): p.error('invalid s/b')
    with open(a.t) as f: r=simulate(records(f),Cache(2**a.s,a.E,2**a.b),Cache(*a.l2) if a.l2 else None,a.mode,a.prefetch)
    c=r['l1'];print(json.dumps(r) if a.json else f"hits:{c['hits']} misses:{c['misses']} evictions:{c['evictions']}")
