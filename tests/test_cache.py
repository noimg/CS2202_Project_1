import sys,unittest,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cache import Cache,records,simulate
class Tests(unittest.TestCase):
 def test_hand_yi(self):
  with open(Path(__file__).resolve().parents[1]/'cachelab-handout/traces/yi.trace') as f:r=simulate(records(f),Cache(16,1,16))['l1']
  self.assertEqual((r['hits'],r['misses'],r['evictions']),(4,5,3))
 def test_three_c(self):
  c=Cache(2,1,1)
  for x in [0,2,0,1,2]:c.access(x)
  self.assertEqual([c.stats[x] for x in ['compulsory','conflict','capacity']],[3,1,1])
 def test_shadow_updated_on_hits(self):
  c=Cache(2,1,1)
  for a in [0,1,0,2,1]:c.access(a)
  self.assertEqual(c.stats['misses'],3)
 def test_modify_ignore_i_split(self):
  r=simulate(records(['I 0,8',' M 3,2']),Cache(2,1,4),mode='split')['l1']
  self.assertEqual((r['hits'],r['misses']),(2,2))
 def test_hierarchy(self):
  r=simulate([('L',x,1) for x in [0,2,0]],Cache(1,1,1),Cache(4,1,1))
  self.assertEqual(r['l1']['misses'],3);self.assertEqual(r['l2']['misses'],2)
 def test_random_independent_list_oracle(self):
  rng=random.Random(2202)
  for S in [1,2,8]:
   for E in [1,2,4]:
    c=Cache(S,E,16);sets=[[] for _ in range(S)];hits=misses=evictions=0
    for _ in range(2000):
     a=rng.randrange(2**12);b=a//16;q=sets[b%S]; hit=b in q
     if hit:hits+=1;q.remove(b)
     else:
      misses+=1
      if len(q)==E:q.pop(0);evictions+=1
     q.append(b);self.assertEqual(c.access(a),hit)
    self.assertEqual((c.stats['hits'],c.stats['misses'],c.stats['evictions']),(hits,misses,evictions))
    self.assertEqual(sum(c.stats[k] for k in ['compulsory','capacity','conflict']),misses)
 def test_prefetch_positive_negative(self):
  for addresses,better in [(list(range(32)),True),([0,2]*16,False)]:
   plain=simulate([('L',a,1) for a in addresses],Cache(1,2,1))
   enhanced=simulate([('L',a,1) for a in addresses],Cache(1,2,1),prefetch=True)
   self.assertEqual(enhanced['l1']['misses']<plain['l1']['misses'],better)
 def test_invalid(self):
  for x in [(0,1,1),(3,1,1),(1,0,1),(1,1,3)]:
   with self.assertRaises(ValueError):Cache(*x)
  with self.assertRaises(ValueError):list(records([' L zz,4']))
if __name__=='__main__':unittest.main()

