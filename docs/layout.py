"""Local PDF typography and chart primitives. All measurements in points, y downward."""
from pathlib import Path
import os,json,math,csv,re,sys
from datetime import datetime,timezone,timedelta
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
D=Path(__file__).resolve().parent;P=D.parent;R=P/'results'
def getj(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def getcsv(path):
 with path.open(encoding='utf-8-sig') as stream:return list(csv.DictReader(stream))
def keyed(path,field='tag'):return {x[field]:x for x in getcsv(path)}
TEAM=getj(D/('team.json' if (D/'team.json').exists() else 'team.template.json'))
assert len(TEAM['members'])==3
if all(m['percent'] is not None for m in TEAM['members']):
 assert all(0<=m['percent']<=100 for m in TEAM['members']) and abs(sum(m['percent'] for m in TEAM['members'])-100)<1e-8
READY=bool(TEAM['team'] and all(m['name'] and m['student_id'] and m['confirmed'] and m['work'] and m['responsibility'] and m['percent'] is not None for m in TEAM['members']) and all(TEAM['authors'].values()) and all(TEAM['phases'].values()) and all(TEAM.get('planned_dates',{}).get(k) for k in TEAM['phases']))
for k,f in [('R','msyh.ttc'),('B','msyhbd.ttc'),('M','consola.ttf'),('MB','consolab.ttf')]:
 path=os.environ.get('P3_FONT_'+k,'C:/Windows/Fonts/'+f)
 pdfmetrics.registerFont(TTFont(k,path))
NAVY='#102F46';INK='#143045';BODY='#254057';DIM='#4B6374';MUTE='#597182';PAPER='#FFFFFF'
BLUE='#245A91';TEAL='#006E64';SEA='#008578';ICE='#EAF3F5';SOFT='#ECF6F2';WARM='#FFF2E7'
RUST='#AD451F';ORANGE='#DC6435';PALE='#C9DAE0';GREY='#F3F6F8';DARK='#091F30'
def width(t,size,font='R'):return pdfmetrics.stringWidth(str(t),font,size)
def wordwrap(text,w,size=10,font='R'):
 lines=[]
 for part in str(text).split('\n'):
  buf=''
  for tok in re.findall(r'[A-Za-z0-9_+/\\.-]+|.',part):
   if width(tok,size,font)>w:
    if buf:lines.append(buf.strip());buf=''
    for ch in tok:
     if width(buf+ch,size,font)>w:lines.append(buf.strip());buf=''
     buf+=ch
    continue
   if buf and width(buf+tok,size,font)>w:
    if tok in '，。！？）》】、,.)%）' or buf[-1] in '《（【“':
     carry=buf[-1];buf=buf[:-1]
    else:carry=''
    lines.append(buf.strip());buf=carry
   buf+=tok
  lines.append(buf.strip())
 return lines
def n(v,d=6):return f'{float(v):.{d}f}'
def pc(v,d=2):return f'{100*float(v):.{d}f}%'
def gain(v,u):return 1-float(v)/float(u)
class Sheet:
 def __init__(self,path,size=A4):
  self.path=path;self.W,self.H=size
  self.pdf=canvas.Canvas(str(path),pagesize=size,pageCompression=1,invariant=1)
  self.pdf.setAuthor('CS2202 · P3 / AI 辅助实验记录')
  self.pdf.setTitle('P3 设计存储层次 · 固定面积下的平均访问时间')
  self.idx=0;self.lines=[];self.l=42;self.w=self.W-84
 def rect(self,x,y,w,h,color):
  p=self.pdf;p.setFillColor(HexColor(color));p.rect(x,self.H-y-h,w,h,stroke=0,fill=1)
 def line(self,x,y,u,v,color=PALE,thick=.7):
  p=self.pdf;p.setStrokeColor(HexColor(color));p.setLineWidth(thick);p.line(x,self.H-y,u,self.H-v)
 def dot(self,x,y,r,color):
  self.pdf.setFillColor(HexColor(color));self.pdf.circle(x,self.H-y,r,fill=1,stroke=0)
 def text(self,x,y,t,size=10,font='R',c=BODY,align='l',limit=None):
  t=str(t)
  if not t:return
  a=width(t,size,font)
  if limit is not None and a>limit+.05:
   revised=size*limit/a
   if revised<size*.8:raise ValueError(('too wide',self.idx,t,x,y,a,limit))
   size=revised;a=width(t,size,font)
  left=x-(a if align=='r' else .5*a if align=='c' else 0)
  if left<-.05 or left+a>self.W+.05 or y<0 or y+size>self.H:
   raise ValueError(('Outside page',self.idx,left,y,t))
  missing=set(ch for ch in t if ord(ch) not in pdfmetrics.getFont(font).face.charWidths and ch!=' ')
  if missing:raise ValueError(('Missing glyph',font,t,missing))
  self.pdf.setFont(font,size);self.pdf.setFillColor(HexColor(c))
  self.pdf.drawString(left,self.H-y-size*.88,t)
  self.lines.append((self.idx,left,y,a,size,t))
 def par(self,x,y,w,t,size=10.1,lead=16.6,font='R',c=BODY):
  for row in wordwrap(t,w,size,font):
   self.text(x,y,row,size,font,c,limit=w)
   y+=lead
  return y
 def begin(self,title,part='设计与实现',sub=None):
  self.idx+=1;p=self.pdf;self.rect(0,0,self.W,6,NAVY)
  self.rect(0,0,125,6,SEA)
  self.text(42,25,'CS2202    /    P3',10,'MB',TEAL)
  self.text(158,25,part,9.1,'B',DIM)
  self.text(self.W-42,25,'章节主笔  '+(TEAM['authors'].get(part) or '待成员确认'),8.5,'R',DIM,'r',209)
  self.line(42,47,self.W-42,47)
  self.text(42,64,title,23.4,'B',INK,limit=self.w)
  if sub:self.text(42,101,sub,10.3,'R',DIM,limit=self.w)
  dest='p'+str(self.idx);p.bookmarkPage(dest);p.addOutlineEntry(title,dest,level=0)
  return 131 if sub else 112
 def finish(self,evidence='',y=None):
  if y is not None and y>768:raise ValueError(('Too tall',self.idx,y))
  if evidence:
   end=self.par(42,770,self.w,evidence,7.7,11,'R',DIM)
   if end>794:raise ValueError(('Long source',self.idx,evidence))
  self.line(42,797,self.W-42,797)
  self.text(42,807,'CS2202  /  计算机组成原理     ·     设计存储层次',8,'R',DIM)
  self.text(self.W-80,807,'AI 辅助研究记录' if READY else 'AI 辅助研究记录  /  贡献待确认',8,'R',DIM,'r')
  self.text(self.W-42,805,f'{self.idx:02d}',11,'MB',TEAL,'r')
  self.pdf.showPage()
 def save(self):
  self.pdf.save()
  print(self.path.name,self.idx,'pages',self.path.stat().st_size,'bytes')
 def head(self,y,t,k='',x=42):
  self.text(x,y,t,13,'B',INK,limit=self.w)
  if k:self.text(self.W-42,y+2,k,8.8,'R',DIM,'r',200)
  return y+24
 def note(self,y,cap,t,kind='teal',size=10):
  ic,bg=(TEAL,SOFT) if kind=='teal' else (RUST,WARM)
  lines=wordwrap(t,self.w-29,size,'R');h=35+len(lines)*16
  self.rect(42,y,self.w,h,bg);self.rect(42,y,3,h,ic)
  self.text(56,y+9,cap,10.6,'B',ic)
  self.par(56,y+28,self.w-29,t,size,16,'R',BODY)
  return y+h+15
 def table(self,y,columns,rows,widths=None,align=None,x=42,w=None,size=9,lead=13,pad=6,shade=(),mono=()):
  w=w or self.w;widths=widths or [1]*len(columns)
  assert len(columns)==len(widths) and all(len(r)==len(columns) for r in rows)
  widths=[w*b/sum(widths) for b in widths];align=align or 'l'+'r'*(len(columns)-1)
  for i,r in enumerate([columns]+list(rows)):
   items=[]
   for j,(a,span) in enumerate(zip(r,widths)):
    font=('MB' if not i else 'M') if j in mono and i else 'B' if i==0 or i-1 in shade else 'R'
    ss=size-.25 if not i else size
    spans=wordwrap(str(a),span-11,ss,font)
    items.append((font,ss,spans))
   length=max(len(v[-1]) for v in items);h=length*lead+2*pad
   color=NAVY if not i else SOFT if i-1 in shade else GREY if i%2==0 else PAPER
   self.rect(x,y,w,h,color);u=x
   for j,(span,(font,ss,parts)) in enumerate(zip(widths,items)):
    X=u+(span/2 if align[j]=='c' else 5.5 if align[j]=='l' else span-5.5)
    Y=y+(h-len(parts)*lead)/2+(lead-ss)*.36
    for part in parts:
     self.text(X,Y,part,ss,font,PAPER if not i else TEAL if i-1 in shade else INK,align[j],span-10);Y+=lead
    u+=span
   y+=h
  self.line(x,y,x+w,y)
  return y+15
 def bullet(self,y,k,t,size=10.1,lead=16.5):
  self.text(42,y,k,10.2,'B',TEAL,limit=82)
  return self.par(132,y,self.w-90,t,size,lead)+8
