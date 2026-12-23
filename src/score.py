from pathlib import Path
from statistics import fmean
import sys, csv
def rows(p):
 with open(p, encoding='utf-8-sig')as f:return list(csv.DictReader(f))
d=Path('tests/data');out=Path('reproductions');out.mkdir(exist_ok=True)
if sys.argv[1]=='--check-new':
 r=rows(out/'new.csv')
 assert len(r)==60*17 and r==rows(d/'new.csv')
 print('PASS 60 fresh traces, 1020 counter records')
else:
 def ordered(z):return sorted(z,key=lambda r:(r['program'],r['seed'],r['lines']))
 r=rows(sys.argv[1])
 assert len(r)==144 and ordered(r)==ordered(rows(Path('experiments/results.csv')))
 arr=rows(d/'arrays.csv')
 T1,T2=[int(a['hit_fs'])/1e6 for a in arr]
 with (out/'scores.csv').open('w',newline='')as f:
  w=csv.writer(f);w.writerow(['lines','area_mm2','memory_ns','amat_ns'])
  for v in rows(d/'victim.csv'):
   z=[t for t in r if t['lines']==v['lines']]
   assert len(z)==24 and float(v['total_mm2'])<=1.343251
   for x in z:
    assert int(x['vc_swaps'])+int(x['N2'])==int(x['M1'])
    for l in '12':
     assert sum(int(x[k+l])for k in ['cold','capacity','conflict'])==int(x['M'+l])
   for mem in (50,100,150):
    t=fmean(T1+(int(x['Nv'])*int(v['hit_fs'])/1e6+int(x['N2'])*T2+mem*int(x['M2']))/int(x['N1']) for x in z)
    w.writerow([v['lines'],v['total_mm2'],mem,t])
    if mem==100:
     print('VC %2s lines | AMAT %.9f ns'%(v['lines'],t))
     if v['lines']=='0':assert abs(t-.2802340051555767)<1e-13
 print('PASS 144 records, two levels, 3C, traffic and area')

