// CS2202 P3, independent two-level demand replay for the selected classical design.
// L1 2 KiB, 2 ways, 64 B. L2 128 KiB, 2 ways, 4096 B. No back invalidation.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>
using namespace std;
using U=uint64_t;
constexpr U EMPTY=~U(0);
static void require(bool t,const char* m){if(!t)throw runtime_error(m);}
uint32_t draw(uint32_t x){x^=x<<13;x^=x>>17;x^=x<<5;return x;}
struct BIP {
 U tag[2]={EMPTY,EMPTY};
 uint32_t rng=0;
 int victim=0;
 // Return true on a miss. Resolve the victim using the old priorities.
 bool access(U line,U& old){
  old=EMPTY;
  if(tag[0]==line||tag[1]==line){
   victim=tag[0]==line?1:0;return false;
  }
  int w=tag[0]==EMPTY?0:tag[1]==EMPTY?1:victim;
  bool first=tag[0]==EMPTY;
  old=tag[w];tag[w]=line;
  rng=draw(rng); // one draw for every miss, including cold fills
  victim=(first || rng%1024<148)?1-w:w;
  return true;
 }
};
struct MFU {
 U tag[2]={EMPTY,EMPTY},count[2]={};int last=0;
 bool access(U page,bool& evicted){
  evicted=false;
  if(tag[0]==page||tag[1]==page){
   last=tag[1]==page;++count[last];return false;
  }
  int w=tag[0]==EMPTY?0:tag[1]==EMPTY?1:
        count[0]==count[1]?1-last:count[1]>count[0];
  evicted=tag[w]!=EMPTY;tag[w]=page;count[w]=1;last=w;return true;
 }
};
struct Stats {
 U n=0,m=0,ev=0,first=0,cap=0,conf=0;
 unordered_set<U> seen;
 vector<U> fa;
 // The full-associative reference is updated on hits as well as misses.
 void record(U key,bool miss,bool replaced){
  ++n;ev+=replaced;
  auto it=find(fa.begin(),fa.end(),key);
  bool absent=it==fa.end();bool cold=seen.insert(key).second;
  if(miss){++m;if(cold)++first;else if(absent)++cap;else ++conf;}
  if(!absent)fa.erase(it);
  fa.insert(fa.begin(),key);if(fa.size()>32)fa.pop_back();
 }
 void output()const{
  require(first+cap+conf==m&&ev<=m&&m<=n,"counters");
  cout<<','<<n<<','<<m<<','<<ev<<','<<first<<','<<cap<<','<<conf;
 }
};
vector<U> load(const string& path){
 ifstream in(path);require(bool(in),"file missing");vector<U> input;U start,size;char op,sep;
 while(in>>op){
  require(bool(in>>hex>>start>>sep>>dec>>size)&&sep==','&&size&&start<=EMPTY-(size-1),"invalid record");
  if(op=='I')continue;
  require(op=='L'||op=='S'||op=='M',"bad op");
  for(int part=0;part<1+(op=='M');part++)
   for(U b=start/64;b<=(start+size-1)/64;b++)input.push_back(b);
 }
 require(in.eof()&&!input.empty(),"input error");return input;
}
struct Request{U block,old;};
void replay(const vector<U>& input,const string& name,uint32_t seed){
 BIP top[16];for(auto& g:top)g.rng=seed;
 Stats l1;vector<Request> stream;
 for(auto b:input){
  U old;bool miss=top[b%16].access(b,old);
  l1.record(b,miss,old!=EMPTY);
  if(miss)stream.push_back({b,old});
 }
 for(int lines:{0,2,4,8,16,32}){
  Stats l2;MFU bottom[16];vector<U> vc;U probes=0,swaps=0;
  for(auto [b,old]:stream){
   if(lines){
    ++probes;
    auto it=find(vc.begin(),vc.end(),b);bool hit=it!=vc.end();
    if(hit)vc.erase(it);
    if(old!=EMPTY){
     vc.insert(vc.begin(),old);if((int)vc.size()>lines)vc.pop_back();
    }
    if(hit){++swaps;continue;}
   }
   bool ev;auto page=b/64;
   bool miss=bottom[page%16].access(page,ev);l2.record(page,miss,ev);
  }
  require(l2.n+swaps==l1.m,"traffic");
  cout<<name<<','<<seed<<','<<lines;l1.output();cout<<','<<probes<<','<<swaps;l2.output();cout<<'\n';
 }
}
void examples(){
 U old;BIP a;a.rng=2202;string events;
 for(U b:{0,16,0,32,48,0}) events+=a.access(b,old)?'M':'H';
 require(events=="MMHMMH"&&a.tag[0]==0&&a.tag[1]==48,"L1 example");
 BIP b;b.rng=2202;
 for(U x:{0,16,32,48,64})b.access(x,old);
 require(b.victim==0&&b.rng%1024==83,"BIP promotion");
 MFU q;bool ev;events.clear();
 for(U p:{0,16,0,0,32,16})events+=q.access(p,ev)?'M':'H';
 require(events=="MMHHMH"&&q.tag[0]==32&&q.tag[1]==16,"MFU example");
 MFU t;for(U p:{0,16,0,16,32})t.access(p,ev);
 require(t.tag[0]==32&&t.tag[1]==16,"LRU tie");
 cout<<"PASS BIP insertions, priority changes, MFU and LRU tie\n";
}
int main(int argc,char**argv)try{
 if(argc==2&&string(argv[1])=="--test"){examples();return 0;}
 require(argc>1,"classic FILE.trace ...");
 cout<<"program,seed,lines,N1,M1,evict1,cold1,capacity1,conflict1,Nv,vc_swaps,N2,M2,evict2,cold2,capacity2,conflict2\n";
 for(int j=1;j<argc;j++){
  string path=argv[j],name=path.substr(path.find_last_of("/\\")+1);
  if(name.size()>=6&&name.substr(name.size()-6)==".trace")name.resize(name.size()-6);
  auto t=load(path);for(uint32_t seed:{2202u,1234567u,314159265u})replay(t,name,seed);
 }
 return 0;
}catch(const exception& err){cerr<<err.what()<<'\n';return 1;}

