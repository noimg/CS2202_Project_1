from layout import *
from itertools import combinations
from pypdf import PdfReader
from statistics import fmean
M=P/'reproductions'; E=P/'experiments'; V=E/'validation'

def validate(sheet):
 bypage={}
 for i,x,y,w,h,s in sheet.lines:
  bypage.setdefault(i,[]).append((x,y,w,h,s))
 collisions=[]
 for i,v in bypage.items():
  for (x,y,w,h,s),(a,b,c,d,t) in combinations(v,2):
   if min(x+w,a+c)-max(x,a)>.3 and abs(y-b)<min(h,d)*.68:
    collisions.append((i,s[:25],t[:25]))
 print(sheet.path.name,'overlaps',len(collisions),collisions[:4],flush=True)
 assert not collisions
def contribution(f):
 f.idx+=1;f.pdf.bookmarkPage('statement');f.pdf.addOutlineEntry('贡献声明','statement')
 f.rect(0,0,f.W,192,NAVY);f.rect(42,36,37,3,'#46D1AB')
 f.text(42,54,'CS2202   /   COURSE PROJECT    ·    P3',10.7,'MB','#82DFCA')
 f.text(42,85,'设计存储层次',30,'B',PAPER)
 f.text(42,139,'固定面积下，哪些缓存配置和驱逐决策能降低平均访问时间？',12.8,'R','#DEEDF2')
 for a,k in enumerate([11,10,9,6,4,4]):
  for j in range(k):
   f.rect(399+13*j,46+a*13,10,10,'#55BDA9' if j==k-1 or j==2 else '#3C6581')
 f.text(42,215,'贡献声明',19,'B',INK)
 f.text(f.W-42,221,'组号  '+(str(TEAM['team']) or '待填写'),10,'B',TEAL,'r')
 f.text(42,251,'表 1     团队成员、工作范围及确认情况',9.6,'B',DIM)
 y=272
 f.rect(42,y,f.w,26,NAVY)
 span=[116,104,161,54,f.w-435];x=42
 for title,w in zip(['姓名与学号','负责范围','具体完成的工作','占比','本人确认'],span):
  f.text(x+7,y+8,title,9,'B',PAPER);x+=w
 y+=26
 for i,m in enumerate(TEAM['members']):
  f.rect(42,y,f.w,79,GREY if i%2==0 else PAPER)
  vals=[(m['name'] or '成员 '+str(i+1))+'\n'+(str(m['student_id']) or '学号待填写'),m['responsibility'] or '待成员填写',m['work'] or '待成员填写',str(m['percent'])+'%' if m['percent']!=None else '待填','已确认' if m['confirmed'] else '待确认']
  x=42
  for j,(w,text) in enumerate(zip(span,vals)):
   end=f.par(x+7,y+14,w-13,text,9.3,14.1,'B' if not j else 'R',INK if j==0 else DIM)
   assert end<=y+76,('贡献内容超出',i,j)
   if j in [3,4] and not m['confirmed']:f.line(x+7,y+63,x+w-8,y+63,MUTE,.5)
   x+=w
  y+=79
 f.line(42,y,f.W-42,y)
 y+=17
 if READY:
  y=f.note(y,'确认范围','贡献占比合计 100%。请各成员在提交时复核本人填写的信息、分工和章节署名。')
 else:
  y=f.note(y,'第 1 组研究稿，贡献与日期待核实','三名成员须按实际工作填写贡献，占比合计 100%，并分别签名或确认。还须核实原计划日期、阶段负责人和章节主笔。','rust')
 y=f.head(y+5,'AI 参与和资料来源')
 y=f.par(42,y,f.w,'OpenAI Codex 参与了题面整理、环境配置、代码与测试编写、参数搜索、算法设计、结果检查及文稿制作。用户给出了执行目录、基线顺序和研究目标。对话记录不能证明成员各自完成的工作。组员应独立复核后据实填写贡献。',10.1,16.6)
 y=f.par(42,y+9,f.w,'参考实现、课程数据、PolyBench 和 CACTI 由课程材料提供。报告列出了公开参考资料。实验仅在本机运行，未执行课程提交。',10.1,16.6)
 f.finish('依据  CS2202 Course Project Handout，第 6–9 页。分工、贡献与确认不得由工具推定。',y)
def v(x,k):return n(x,k)
def plus(x):return f'{float(x):+.3f}%'
def roadmap(f,preview=False):
 y=f.begin('研究路线与转折','过程与记录','按北京时间记录实验里程碑。计划与负责人由组员核实。')
 items=[]
 keys=['准备与对拍','确定网格','扩展对照','新算法','独立验证','复现与展示']
 for k,name,plan,time,result in getj(D/'timeline.json'):
  phase=keys[k]
  target=TEAM.get('planned_dates',{}).get(phase) or '待核实'
  items.append([name,plan+'\n'+target,time,result,TEAM['phases'][phase] or '待确认'])
 y=f.head(y,'表 2    按实验记录重建的时间线','时间为北京时间，月 / 日与时分')
 y=f.table(y,['阶段','任务与计划日期','实际记录','结论与下一步','负责人'],items,[80,107,80,182,62],'lllll',size=8.8,lead=11.9,pad=3.6)
 y=f.bullet(y,'计划与日期','实际日期沿用原始实验记录的锁定或完成时间。原计划日期须由负责人根据项目初始计划核实。')
 y=f.bullet(y,'方案取舍','早期实验存在针对特定输入调参的风险。本稿比较 BIP + MFU 与两级 LRU，把看过的 466 个实例全部标成历史数据。新的 60 例只用来检验，不能用来重新选择阈值。')
 y=f.bullet(y,'采样中断','临时空间曾不足。核对已有包与散列，恢复已完成的导出，重跑未完成的批次。锁定的输入和比较规则未改变。')
 y=f.note(y+3,'贡献与留档','负责人、章节主笔和贡献由成员自行确认。本仓库保留历史计数、失利样本、筛选边界及两种经典方案的对照。')
 f.finish('时间线见 docs/timeline.json。独立采集回执见 results/classic-v2 和 classic-v7 两个目录。',y)

def prompts(f):
 src=getj(D/'prompts.json')
 for page,batch in enumerate([src[:2],src[2:4],src[4:6],src[6:]]):
  y=f.begin('关键提示词与验证记录  '+['Ⅰ','Ⅱ','Ⅲ','Ⅳ'][page],'过程与记录','共七条，按发生顺序保留原文。内容涉及基线、筛选、反例、独立验证与最终对照。')
  for j,m in enumerate(batch):
   i=j+1+2*page
   y=f.head(y,f'{i:02d}    '+m['goal'],'提示词原文，未删节')
   h=9.85 if i==1 else 10.2;lead=15.75 if i==1 else 16.8
   rows=wordwrap(m['prompt'],f.w-24,h)
   f.rect(42,y,f.w,len(rows)*lead+15,GREY);f.rect(42,y,2,len(rows)*lead+15,TEAL)
   y=f.par(54,y+7,f.w-24,m['prompt'],h,lead,'R',INK)+19
   for k,t in [('answer','回复要点'),('check','如何验证'),('result','处理结果'),('lesson','经验')]:
    f.text(42,y,t,9.2,'B',TEAL)
    y=f.par(101,y,f.w-59,m[k],10.0,15.9)+6
   y+=13
  if page==1:
   y=f.note(y+13,'怎样确认材料未被改动','将题面、指南和软件包的文件散列与材料清单逐项比对。所有构建与测试在 Project 目录内完成，原包只读。离线客体没有虚拟网卡。',size=9.8)
  if page==2:
   y=f.note(y+10,'如何判定本轮结果','最早用于独立验证的输入后来进入开发集。所有旧数据均与本次 60 个新规模分开报告。',size=9.8)
  if page==3:
   y=f.head(y+2,'哪些结果能用来回答课程问题')
   y=f.bullet(y,'先验证','Cache Lab 验证单级 LRU。Cachegrind 单独核对访问统计。每次失效都在同容量全相联 LRU 模型上找出 3C 类别。')
   y=f.bullet(y,'再定基线','同一节点下由 CACTI 决定阵列面积与延时。先找主测上的已有策略，再用相同阵列单独比较各级的贡献。')
   y=f.bullet(y,'再问代价','同一块控制器的比较共用时钟。若各设计独立布线，就允许两者使用不同的通过周期，另外计算主存拍数与等待。两种比较各自回答一个问题。')
   y=f.note(y+7,'保留失败','不把改变输入、地址布局、预取开关、程序权重或延迟假设后的收益算给驱逐策略。额外用例的成绩与主测分开。')
  f.finish('来源  本次本机委托与连续对话。AI 根据保存的执行记录整理回复要点，成员须复核表述和本人参与情况。',y-12)

def methods(f):
 y=f.begin('从访存轨迹到 AMAT','设计与实现','目标是在给定程序组和面积上限下，尽量缩短一次 L1 数据访问的平均等待时间。')
 y=f.head(y,'图 1    一次需求访问的串行通路','示意图，箭头表示未命中后的请求')
 for i,(a,b) in enumerate([('L1 数据','每次都查'),('可选 VC','可选，按需查'),('L2 数据','真实到达次数'),('主存','额外 100 ns')]):
  x=42+134*i;f.rect(x,y,109,59,SOFT if i==1 else NAVY)
  f.text(x+54.5,y+10,a,12,'B',TEAL if i==1 else PAPER,'c')
  f.text(x+54.5,y+33,b,9.1,'R',TEAL if i==1 else '#D4E6EF','c')
  if i<3:f.text(x+121,y+18,'→',14,'B',TEAL,'c')
 y+=72
 y=f.par(42,y,f.w,'N 是 L1 数据访问数，M1、M2 为两级未命中数，N2 是实际到达 L2 的访问数。H 表示等待辅助缓存的次数。无辅助时取 H = 0。t1、t2、tS 为对应 CACTI 组织的访问延迟。',9.85,15.8)
 y+=8;f.rect(42,y,f.w,45,ICE)
 f.text(42+f.w/2,y+14,'AMAT = t1 + (H × tS + N2 × t2 + M2 × Tmem) / N',12.4,'MB',INK,'c',f.w-12)
 y+=56
 y=f.par(42,y,f.w,'L1 行长不大于 L2 且无增强时，N2 = M1。使用局部缺失率写成 t1 + (M1/N) × (t2 + (M2/N2) × Tmem)，结果相同。若 B1 大于 B2，一条 L1 装入会以地址升序查询 B1/B2 个子行。若 B2 较大，仅把本次请求的 L1 行放进 L1。两个层次非强制包含。',9.9,16)+13
 y=f.head(y,'表 2a    固定条件和评价口径','面积、时间与访问均按同一套规则计算')
 y=f.table(y,['项目','本次取值','选择依据'],[
 ['面积上限','1.343251 mm²','课程指定同工艺下 32 KiB L1d 加 256 KiB L2，均 8 路。取 64 B 行、单 bank、normal 作为参照。'],
 ['物理建模','CACTI 7，45 nm','课程包有完整节点参数，无需插值。沿用 UCA、360 K、ECC、单读写端口。128 位端口对应最小的 16 B 行。'],
 ['主存增量','100 ns','取自文献 [1]。另测 50 和 150 ns，均为本实验设定的敏感性点。'],
 ['计分单位','每次 L1 数据访问','题面未指定跨程序权重。每个配置按随机种子取均值，再对 8 个程序与规模组合等权平均。另比较访问量加权。'],
 ['轨迹','PolyBench/C 两种规模','GCC 11.2、-O2、非 PIE，Lackey 内核标记间的完整数据流。每一程序开头清空缓存和预测状态。']],
 [82,140,289],'lll',size=9.1,lead=13.6,pad=5)
 y=f.note(y+1,'如何读计时结果','主结果使用 CACTI 阵列延迟，另对原八例的控制网表加入时钟取整、等待和启动开销。程序等权的理由是避免较大输入独占评价。两种模型都不代表完整 CPU 的执行时间。')
 f.finish('依据  课程题面第 4 节、P3 入门指南、课程 cache.cfg 与 docs/protocol.md。公开资料 [1] 详见复现附录。',y)


def validation(f):
 y=f.begin('先验证事件口径，再计算时间','正确性验证','所有对照均冷启动。L1 按写分配，I 取指仅进入需要取指的全程对照。')
 y=f.head(y,'表 3    从单级参考到两级回放','比较对象与通过条件')
 rows=[
 ['课程参考','csim-ref，LRU','400 组','原始对拍的命中、未命中及驱逐计数全部与课程参考一致。'],
 ['真实程序','PolyBench 与 csim-ref','9 组','复核非教学短轨迹的单级事件。'],
 ['两级事件','Cachegrind 全程','16 × 9 项','I、D 及共享末级的访问和缺失逐项相同。'],
 ['数值输出','内核前后加标记','16 组','原始与标记版的数组文本转储逐字节相同。'],
 ['独立回放','逐个子行与组内合并','201 组','含 121 个策略对和 80 个边界例。修正驱逐统计后全部通过。'],
 ['新增规模','30 个程序各两档','60 × 9 项','逐项核对全程计数，另验原版与加标记版的输出一致。'],
 ['重合子空间','两套两级引擎','34,762 × 8','逐条比较两个引擎在相同行长上的计数。']]
 y=f.table(y,['层次','依据','样本数','判定'],rows,[80,119,82,230],'llll',size=9.1,pad=4.5)
 y=f.head(y+2,'同一段程序，为什么会差一次？')
 y=f.par(42,y,f.w,'GEMM MINI 使用 64 组、8 路、64 B 行。按 csim-ref 的起始地址规则，全程有 2,429 次数据未命中。按 Cachegrind 的数据事件定义，则有 2,430 次。正式搜索只截取两个内核标记之间的数据访问，冷启动得到 233 次。三个计数适用的范围不同。')+10
 y=f.bullet(y,'Cache Lab','忽略取指，M 展开为先读后写。起始地址决定所属行。yi.trace 的手算样例为 4 次命中、5 次未命中、3 次驱逐，详见 docs/getting-started.md。')
 y=f.bullet(y,'Cachegrind','对应全程的读改写按一个事件统计。跨行时维护两行，但只汇报一次引用。I1 与 D1 共享末级。全程对照可发现只回放数据流时遗漏的末级流量。')
 y=f.bullet(y,'正式模拟','分别访问所有覆盖行，M 按两次请求处理。L1 行大于 L2 行时，按地址递增读取所有子行。3C 影子按照实际抵达各级的序列更新。')
 y=f.note(y+2,'发现并修复的错误','独立检查最初有 25 个案例的 L2 驱逐统计不符。修正计数后全部通过，原始命中数据与 AMAT 排序未受该处错误影响。修复前的输出见 results/diagnostics/oracle-before.csv。','rust')
 f.finish('证据  results/reference/comparison.csv、linux-check/grid-check.csv、polyref/check.csv、cachegrind-comparison.csv、oracle.csv、overlap.json 与 diagnostics/oracle-before.csv。',y)

def workload(f):
 y=f.begin('哪些缺失值得优先处理','实验与分析','主测使用 BIP 与 MFU。L1 为 2 KiB 两路、64 B 行，L2 为 128 KiB 两路、4 KiB 行。')
 y=f.head(y,'表 4    两级逐程序 3C 分解','每千次 L1 数据访问，三个种子的均值')
 tab=getcsv(E/'final-3c.csv');assert len(tab)==16
 a=[]
 for t in tab:
  if t['level']!='1':continue
  row=[t['program']]
  for level in ['1','2']:
   x,=[z for z in tab if z['level']==level and z['program']==t['program']]
   vals=[float(x[k+'_per_1000'])for k in ['cold','capacity','conflict']]
   assert abs(sum(vals)-float(x['global_per_1000']))<1e-9
   row.extend(v(b,3 if level=='1'else 4)for b in vals)
  a.append(row)
 y=f.table(y,['程序与规模','L1 首次','L1 容量','L1 冲突','L2 首次','L2 容量','L2 冲突'],a,[117,60,70,65,66,66,67],size=9.1,mono=range(1,7),pad=5.4,shade=[7])
 y=f.par(42,y,f.w,'每次访问都更新同容量、同行长、全相联 LRU 影子。实际缺失时，首次触及该行算首次缺失。再次触及时，影子也缺失算容量，影子命中算冲突。非 LRU 的替换失误也可能落到冲突类。L2 只观察实际下传的请求。两个层次共用 L1 分母，便于把次数换成平均代价。',9.7,15.8)+13
 y=f.head(y,'选取四类访问的理由与观测')
 for title,t in [
 ('GEMM','矩阵乘加反复使用多行，预计小缓存留不住工作集。两个规模的 L1 容量项都约为每千次 30 次。SMALL 还有少量 L2 冲突。'),
 ('ATAX','矩阵与向量交错，预期同组竞争明显。MINI 的 L1 容量项为零，冲突却达 35.369 次。SMALL 的首要限制转为容量，不能把两者合在一起解释。'),
 ('Jacobi-2D','交替扫描两个网格，邻域复用有规律。两个规模的 L1 容量项均超过 43 次，冲突为零。仅调整同组驱逐并不保证节省。'),
 ('Nussinov','区间动态规划访问跨度变化，代表不规则访问。SMALL 每千次有 286.698 次 L1 容量缺失。L2 冲突虽只有 0.2134 次，乘以 100 ns 后却约占每次请求 21.3 ps。')]:
  y=f.bullet(y,title,t,9.95,16)
 y=f.par(42,y+3,f.w,'另用 Floyd-Warshall、2mm、Seidel-2D 与 SYRK 做早期复核。后续扩展输入的成绩单独报告。',9.6,15.4,'B',TEAL)
 f.finish('证据  experiments/final-3c.csv 与 results.csv。取 course8、10148 / 47 的全部记录。一级保留三位、二级保留四位小数。',y)


def references(f):
 y=f.begin('资料、工具与研究边界','复现附录','下列标题可点击访问来源。原始课程材料及采集版本见材料清单与摘要。')
 y=f.head(y,'课程材料')
 y=f.par(42,y,f.w,'CS2202 Course Project Handout 第 5 页、第 7–9 页，P3 入门指南和材料清单。按课程提供的 Cache Lab、PolyBench/C 4.2.1 beta、CACTI 源码运行。全部原始包以散列锁定。任务中的面积、验证对象、基准类别与可选增强均来自题面。',9.85,16)+15
 y=f.head(y,'公开来源及使用范围')
 refs=[
 ('Dive Into Systems, §11.2.1, Table 1','主存数量级，固定 100 ns 作为基准。','https://diveintosystems.cs.swarthmore.edu/book/C11-MemHierarchy/devices.html'),
 ('gem5 - Replacement Policies','插入、最近性和重引用策略的机制说明。本项目独立实现参数、随机数和平局规则。','https://www.gem5.org/documentation/general_docs/memory_system/replacement_policies/'),
 ('OpenROAD Flow Scripts - Nangate45','公开 45 nm 标准单元平台。控制器使用典型角，不能代替实际晶圆厂签核。','https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/blob/master/flow/platforms/nangate45/README.md'),
 ('OpenROAD - 2024-12-14 release','本机布局布线工具的发行来源，物理建模只用于独立估算控制成本。','https://github.com/Precision-Innovations/OpenROAD/releases/tag/2024-12-14'),
 ('OpenRCX - Parasitics Extraction','布线后寄生参数提取与 SPEF 文件。','https://openroad.readthedocs.io/en/latest/main/openroad/rcx/README.html')]
 for j,(title,meaning,url)in enumerate(refs,1):
  f.text(42,y,'['+str(j)+']',9.45,'MB',TEAL)
  f.text(70,y,title,10.2,'B',BLUE)
  f.pdf.linkURL(url,(70,f.H-y-12,70+width(title,10.2,'B'),f.H-y+2),relative=0,thickness=0)
  y=f.par(70,y+16,f.w-28,meaning,9.4,14.5)+11.4
 y=f.note(y+2,'AI 参与','OpenAI Codex 参与了算法构思、仿真器实现与 C11 移植、实验、硬件验证、作图、报告和展示稿。对拍和检查可以检验具体输出，无法替代团队的真实贡献或答辩。答辩问答禁用 AI。',size=9.7)
 f.finish('资料清单  experiments/materials-sha256.json、docs/protocol.md、docs/classic-holdout.md 和 results/linux-*。',y)






def abstract(f):
 y=f.begin('在指定程序组上选择两级缓存','设计与实现','摘要    在面积预算内，用更短的查询时间抵消小缓存增加的缺失。')
 y=f.par(42,y,f.w,'我们用 Cache Lab 和 Cachegrind 核验模拟器，在四个 PolyBench 内核的 MINI 和 SMALL 数据集上比较经典策略。主存附加延迟取 100 ns。每个程序与规模组合等权，随机策略先对三个种子求均值。主测在已测试的经典方案中选出 L1 双峰插入和 L2 最高频淘汰，平均访问时间为 0.280234 ns。',10.3,17)+14
 y=f.head(y,'表 2b    最终两级配置','工艺为 45 nm，均为两路、16 组、双 bank')
 y=f.table(y,['层次','容量','行长','规则','阵列模式','访问 ns','面积 mm²'],[
 ['L1','2 KiB','64 B','BIP','fast / delay','0.209934','0.037367'],['L2','128 KiB','4 KiB','MFU','normal','0.613210','0.480488']],[48,62,57,62,101,84,97],pad=7)
 y=f.bullet(y,'关于面积','两个阵列总计 0.517855 mm²。原八例另有布线后控制器估算，合计 0.579460 mm²，仍在 1.343251 mm² 的预算内。')
 y=f.bullet(y,'关于速度','同一对阵列使用两级 LRU 时为 0.285601 ns。一级用 BIP、二级用 MFU 时为 0.280234 ns。整体缩短 1.879%。')
 y=f.bullet(y,'关于增强','选取题目要求的受害者缓存实验。2 至 32 行共五档，全部计入面积和每次串行查询开销。没有一档改善八例平均值，最终关闭。')
 y=f.head(y+5,'主要限制')
 y=f.par(42,y,f.w,'额外采集 30 个内核各两种新规模，冻结设计的平均时间为 0.379163 ns。相对同硬件两级 LRU 的平均降幅为 1.319%，按内核成组重采样的 95% 区间从 −0.720% 到 +3.124%。其中 21 个实例慢于两级 LRU。')+15
 y=f.note(y,'如何理解最优','主测排名限于本次离散网格、程序权重和 CACTI 计分假设。缓存插入概率及二级规则具有工作负载依赖性，不能把八例的冠军当作任意程序上的最优解。','rust')
 f.finish('证据  experiments/arrays.csv、results.csv、cost.csv、screen/summary.csv 及 validation 下的汇总和区间。',y)
def mechanism(f):
 y=f.begin('从地址到替换决定','设计与实现','同一条数据请求按各层行长重新计算块号。每级 16 组，每组两个槽位。')
 y=f.head(y,'图 2    地址 1040 开始的 8 字节读取','地址单位为字节，淡绿色标出命中范围')
 y=f.table(y,['层次','数据块范围','块号','组号','块内偏移','请求字节'],[
 ['L1','1024–1087','16','0','16–23','1040–1047'],['L2','0–4095','0','0','1040–1047','1040–1047']],[46,115,61,54,115,120],shade=[0])
 y=f.par(42,y,f.w,'块号 = 地址整除行长，组号 = 块号对 16 取余。一个 4 KiB 大块包含 64 个 64 B 小块。L1 缺失才查 L2，传回所需的小块。命中时 L2 不看见该请求。')+13
 y=f.head(y,'L1    双峰插入策略 BIP')
 y=f.bullet(y,'谁先走','组满时换出低优先级块。命中就保护刚用过的块。遇到空位优先使用空位。首次装入后，下次可以先填另一空位。')
 y=f.bullet(y,'新块排哪里','每组从同一给定种子起步，每次缺失都更新 xorshift32，取低 10 位。小于 148 时保护新块，否则让新块先被淘汰。这样一串只访问一次的块通常反复占用同一位置，偶尔能留下新热点。')
 y=f.bullet(y,'例子','种子 2202，依次读块号 0、16、0、32、48、0。四次缺失抽到 627、585、502、285，块 0 一直保留，最后命中。如果再装入块 64，抽到 83，下一次轮到块 0 优先淘汰。')
 y=f.head(y+3,'L2    最高频淘汰 MFU')
 y=f.bullet(y,'谁先走','只统计实际到达的二级请求。装入计数为 1，命中加一，换出后清除。满组淘汰驻留期访问次数更多者，同频换出最久没访问者。')
 y=f.bullet(y,'例子','读大块 0、16、0、0 后，计数为 3 和 1。大块 32 到达，换出块 0。下次读 16 命中，若改读 0 则缺失。高频可能代表一轮扫描结束，也可能意味着仍有复用。')
 y=f.note(y+1,'理论与参数','参考资料 [2] 描述了 BIP 的插入机制。本项目把阈值、随机数发生器与平局规则明确写入程序。148 是搜索得到的离散阈值，不能从局部性原理唯一推出。')
 f.finish('证据  src/cache_model.h 的 load、bip_access、mfu_access 及 src/classic.c 的 replay、examples。可用 Demo.html 分步复演。',y)
def scope(f):
 y=f.begin('缩短命中路径值得付出多少次缺失','实验与分析','预测    大缓存或更多路可以降低冲突和容量缺失，但每次访问都要支付更高的查询时间。')
 y=f.head(y,'表 5    固定两级 LRU、L2 阵列与 L1 行长','八例等权，时间单位 ns')
 g=getcsv(E/'geometry.csv');data=[]
 for c,w in [(2048,1),(2048,2),(4096,2),(4096,4),(8192,2),(32768,8)]:
  r=[i for i in g if int(i['bytes'])==c and int(i['ways'])==w]
  t=float(r[0]['time_ns']);m,a=[fmean(int(x[k])/int(x['N1']) for x in r)for k in ['M1','M2']]
  data.append([str(c//1024)+' KiB',w,n(t),pc(m,3),pc(a,5),n(t+.613210*m+100*a)])
 y=f.table(y,['L1 容量','路数','L1 查询','L1 缺失率','全局 L2 缺失率','AMAT'],data,[78,46,88,90,116,93],pad=5,shade=[1])
 y=f.par(42,y,f.w,'2 KiB 两路改成 4 KiB 两路，一级时间增加 26.212 ps，减少的二级访问只省回约 14.27 ps。再加到四路，每次查询又增加 19.635 ps，AMAT 继续上升。直接映射的冲突又太多，因此小容量也需要适度相联。')+12
 y=f.head(y,'经典策略搜索的边界')
 y=f.bullet(y,'参数网格','按容量、路数、行长、bank、访问模式与两级策略比较。包括 2,079 个策略和参数编号，其中存在行为等价项。先固定面积，再比较同一组程序。')
 y=f.bullet(y,'精确与排除','课程需求模型 E 下，93,994,006,030 个组合有精确分值，包含等价计算。另有 59,514,468,664 个由下界排除。7 个中止分片的中间值不作完整实测。')
 y=f.bullet(y,'下界推导','给定一级产生的请求，保留已确定的次数，对其余只计必然缺失。实际次数不会更少，各时间系数均为正，因此得到 AMAT 下界。被排除项最小下界 0.289456 ns，比已选方案高 9.222 ps。')
 y=f.note(y,'能复核的范围','交付包可复跑主测、增强与新规模，附搜索汇总和下界表。仓库不含早期全空间的全部中间文件。换主存代价、输入或计分模型后，原排除条件须重新检验。')
 f.finish('证据  experiments/geometry.csv、screen/summary.csv、nearest.csv、excluded.csv、paused.csv。',y)
def victim(f):
 y=f.begin('刚换掉的块值得再存一份吗','实验与分析','预测    同组冲突导致的短期重访最可能受益，首次缺失和远距离复用则很难挽回。')
 a=getcsv(E/'victim.csv');z=getcsv(E/'results.csv')
 def val(x,c):return .209934+(int(x['Nv'])*int(c['hit_fs'])/1e6+int(x['N2'])*.613210+100*int(x['M2']))/int(x['N1'])
 def subset(c,k=''):return [x for x in z if x['lines']==c['lines']and (not k or x['program']==k)]
 def time(c,k=''):return fmean(val(x,c)for x in subset(c,k))
 y=f.head(y,'表 6    受害者缓存串联在 L1 和 L2 之间','全相联 LRU，命中交换，未命中再查 L2')
 y=f.table(y,['行数','查询 ns','增加面积 mm²','阵列合计 mm²','AMAT ns','变慢'],[[c['lines'],n(float(c['hit_fs'])/1e6),n(c['vc_mm2']),n(c['total_mm2']),n(time(c)),pc(time(c)/time(a[0])-1)]for c in a],[45,82,104,107,98,75],pad=4.2,shade=[0])
 y=f.head(y,'表 7    两行受害者缓存的实际效果','每个实例先对三种种子取均值')
 y=f.table(y,['程序与规模','减少 L2 访问次数','关闭时 ns','开启后 ns','差值 ps'],[[k,n(fmean(int(x['vc_swaps'])for x in subset(a[1],k)),2),n(time(a[0],k)),n(time(a[1],k)),n(1e3*(time(a[1],k)-time(a[0],k)),2)]for k in sorted({x['program']for x in z})],[125,124,92,93,77],pad=3.9)
 y=f.par(42,y,f.w,'ATAX MINI 约 64.64% 的 L1 缺失属于冲突。受害者缓存少查了 125 次 L2，却要为每次 L1 缺失付出 0.497311 ns。Jacobi-2D MINI 的冲突为零，两行没有拦下一次。两行方案要把查询压到约 27.35 ps 才能在八例平均上打平，故最终关闭。',9.9,16)
 f.finish('证据  experiments/results.csv 和 victim.csv。差值为开启减关闭，正数表示变慢。',y)

def validation_set(f):
 y=f.begin('冻结后再测，区分规模和程序','实验与分析','预测    如果结构能迁移，则平均收益应在不同程序和尺寸上保持，具体阈值仍可能受样本影响。')
 y=f.par(42,y,f.w,'采样前锁定 45 nm 两级阵列、BIP 阈值 148、MFU、关闭受害者缓存、原三种种子及统计方案。新规模在 MINI 和 SMALL 之间约 20% 与 70% 处取整，重复时按预定规则选邻近值。每个内核的两个新参数组与先前 12 个规模不同。')+12
 S=keyed(V/'summary.csv','group')
 items=[('主测 8 例','training'),('历史常规','historical440'),('历史去 deriche','historical-no-deriche'),('历史步长压力','stride'),('新规模 V2','V2'),('新规模 V7','V7'),('原 4 个内核','original4'),('另 26 个内核','other26'),('新规模合并','new60')]
 y=f.head(y,'表 8    固定参数后对同硬件两级 LRU 的结果','每条轨迹的 AMAT 先对三个原种子平均')
 y=f.table(y,['样本','例数','设计 ns','LRU ns','降幅','胜 / 平 / 负'],[[name,r['count'],n(r['design']),n(r['lru']),plus(r['gain_pct']),r['wins']+' / '+r['ties']+' / '+r['losses']]for name,k in items for r in [S[k]]],[107,40,84,84,81,115],size=9.2,pad=4.6,shade=[8])
 y=f.bullet(y,'如何分组','总共 526 个实验实例，514 份不同的轨迹内容。历史 466 例中有重复内容，按原实验条件列出。新 60 例全部互异且未与历史重复。按规模与按内核两种分法各覆盖同一批 60 例，不重复相加。',9.65,15.6)
 y=f.bullet(y,'为何另列历史','历史常规 440 例的 15.13% 主要来自 deriche。去掉它只剩 0.86%。历史步长压力的访问分布特别，单列保留，不能用它给普通规模加权。',9.65,15.6)
 y=f.bullet(y,'结果怎么读','降幅 = 100% × (1 − 设计均值 / 对照均值)。新样本单例降幅中位数为 0.211%。若按访问次数加权，降幅为 2.141%。两种算法都按相同权重比较。',9.65,15.6)
 y=f.note(y+2,'抽样边界','测试的是新规模。其余 26 个内核未用于最初八例选型，但在历史研究中曾经出现过。全部来自同一数值计算套件，不能等同于未见过的应用领域。','rust',size=9.5)
 f.finish('证据  docs/classic-holdout.md、experiments/traces.csv、historical.csv、new.csv 和 validation/summary.csv。',y)
def uncertainty(f):
 y=f.begin('同一套硬件的两种策略组合','讨论与结论','比较两级 LRU 与一级 BIP、二级 MFU。两条路径的容量、行长、路数和访问时间相同。')
 y=f.head(y,'表 9    逐项复算主测','时间单位 ns。正降幅表示 BIP + MFU 更快。')
 tab=getcsv(V/'paired-training.csv')
 y=f.table(y,['程序与规模','两级 LRU','BIP + MFU','平均访问时间降幅'],[[r['program']if r['program']!='mean'else'八项均值',n(r['LRU_LRU_ns']),n(r['BIP_MFU_ns']),plus(0 if abs(float(r['reduction_pct']))<1e-7 else r['reduction_pct'])]for r in tab],[147,110,116,138],size=9.25,pad=4.65,shade=[8])
 y=f.par(42,y,f.w,'主测 4 胜、1 平、3 负。Nussinov 两个规模分别降低约 4.60% 和 6.67%，其余六项的绝对降幅均低于 0.5%。这说明主测均值受程序构成影响，需在额外规模上独立检验。',9.9,16.1)+11
 y=f.head(y,'新样本的反例与不确定性')
 y=f.bullet(y,'heat-3d V7','两级 LRU 与设计都只访问主存 18 次，一级缺失由 754,976 减到约 603,560，平均时间缩短 12.07%。',9.85,15.8)
 y=f.bullet(y,'gesummv V7','两边均访问主存 26 次，一级缺失从 4,685 增至约 8,003。额外二级查询使平均时间增加 14.29%，是新样本最大相对损失。',9.85,15.8)
 y=f.bullet(y,'成组重采样','按 30 个程序有放回抽样 20,000 次，种子 2202。两种规模和两套方案一起取样，降幅的 2.5% 和 97.5% 分位数为 −0.720% 和 +3.124%。逐个去掉一个程序，降幅仍为 1.018% 至 2.081%。',9.8,15.7)
 y=f.note(y,'结论的边界','新 60 例中 33 胜、6 平、21 负。平均降幅为正，但区间跨零。现有证据仍无法排除参数对选型样本的依赖，也不能保证这套策略对其他应用有优势。','rust',size=9.6)
 f.finish('证据  src/compare.c、experiments/validation 下的 paired-training.csv、paired-new60.csv、uncertainty.csv 和 omit.csv。',y)
def costs(f):
 y=f.begin('主存越慢，二级判断失误越贵','讨论与结论','预测    拉长主存等待会放大 L2 缺失的影响。固定原参数，只改时间系数。')
 y=f.head(y,'表 10    主存敏感性','主测单位 ns，新数据相对两级 LRU 的降幅')
 S=keyed(V/'summary.csv','group')
 y=f.table(y,['附加主存延迟','主测 AMAT','新例 V2','新例 V7','新 60 例'],[[str(m)+' ns',n(.209934+.613210*.08645618829255694+m*.00017284205932697872),*[plus(S[k][field])for k in ['V2','V7','new60']]] for m,field in [(50,'gain50'),(100,'gain_pct'),(150,'gain150')]],[117,99,90,90,115],pad=6,shade=[1])
 y=f.par(42,y,f.w,'主测 M1/N 平均为 8.645619%，M2/N 为 0.0172842%。主存每多等 50 ns，主测增加约 8.64 ps。V7 在 150 ns 时平均值已反转。另将三个种子整体替换，100 ns 新样本平均降幅从 1.319% 变为 1.292%。',9.85,16.1)+12
 y=f.head(y,'表 11    原八例的独立控制器时钟估算','500 ps 固定周期，含时钟取整和实测依赖等待')
 y=f.table(y,['计费方式','不计启动 ns','计启动 ns','控制与阵列 mm²'],[[a,n(r['old_ns']),n(r['with_init_old_ns']),n(r['old_mm2'])]for a,r in zip(['需求请求','加 16 B / 拍传输','再加脏块写回'],getcsv(E/'cost.csv'))],[152,104,106,149],pad=5)
 y=f.bullet(y,'控制面积','45 nm 典型库下，一级和二级的控制逻辑面积估算分别为 0.031329 和 0.030276 mm²。加上两级阵列共 0.579460 mm²。未计入完整 CPU 或外部封装。',9.9,16.1)
 y=f.bullet(y,'如何计时','需求模型总拍数为 N + 2N2 + 200M2 + 依赖等待，原八例未观测到额外依赖等待。传输模型另计每条 L1 补 3 拍、L2 补 255 拍。写回版另付脏行下传与主存成本。',9.9,16.1)
 y=f.note(y+1,'控制开销结论的范围','表 11 汇总原主测的布线后估算。扩展 60 例复核的是课程阵列时间，未对新样本逐事件做布线后控制时序验证。没有实物芯片测量，不能据此保证硬件中依然占优。','rust',size=9.6)
 f.finish('证据  experiments/cost.csv、devices.csv、victim.csv 和 validation/summary.csv。主存出处见 [1]，控制逻辑参考 [3] 至 [5]。',y)
def reproduce(f):
 y=f.begin('复现主测与独立检验','复现附录','在交付目录根部执行。Linux x86-64，GCC 支持 C11 与 pthread，Python 3.10 或更新版本。')
 y=f.head(y,'表 12    可直接执行的入口','复算结果写入 reproductions，原始快照保持只读')
 y=f.table(y,['步骤','命令或路径','校验目标'],[
 ['完整性','sha256sum -c SHA256SUMS','核对包内数据和代码'],
 ['课程主测','sh experiments/run.sh','单元测试、手算示例、144 行计数、18 个时间点'],
 ['扩展检验','sh experiments/run.sh --extended','复跑 60 条新轨迹、比较 1,020 条记录、复算统计区间'],
 ['逐条分析','experiments/validation/programs.csv','526 个实验实例的固定条件比较'],
 ['离线演示','Demo.html','选择地址、单步替换、对照和分组']],[83,217,211],'lll',pad=6)
 y=f.head(y,'数据与复现范围')
 y=f.bullet(y,'原始采集','采集锁和记录见 results/classic-v2、classic-v7。轨迹长度和散列见 experiments/traces.csv。Linux GCC、Valgrind、Cachegrind 按锁内命令运行，未改动内核算法。')
 y=f.bullet(y,'扩展条件','每个实例保存 17 行计数。阈值 0、1024 确定性回放各一次，32、128、256 各三种种子，148 六种。原种子 2202、1234567、314159265，新增 424242、987654321、20261218。')
 y=f.bullet(y,'复现范围','交付包带 8 条主测和 60 条新增轨迹。另以计数表汇总历史 466 例。其余历史轨迹及临时搜索文件未包含。不同地址布局或编译器会改变轨迹，因此主表以锁定文件为准。')
 y=f.note(y+5,'结论与限制','主测选择 BIP 与 MFU，受害者缓存关闭。扩大测试后，整体均值仍低于两级 LRU，部分输入却更慢。控制器成本是单独估算的，无法据此断言布线后仍领先两级 LRU。课程问答禁用 AI。')
 f.finish('证据  src、tests、experiments、results 和 README.md。运行后可逐字段核对 recounters.csv、new.csv。',y)
def build():
 M.mkdir(exist_ok=True)
 f=Sheet(M/'report.pdf')
 for fn in [contribution,roadmap,prompts,abstract,methods,validation,workload,mechanism,scope,victim,validation_set,uncertainty,costs,reproduce,references]:fn(f)
 validate(f);f.save()
 pdf=PdfReader(str(f.path));assert len(pdf.pages)==len(pdf.outline)==18
 for i,p in enumerate(pdf.pages,1):
  t=p.extract_text()
  assert all(k not in t for k in ('\ufffd','\x00','Traceback')),(i,t[:90])
 print('Saved',f.path)
if __name__=='__main__':build()
