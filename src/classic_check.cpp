// Independent validation driver. Preserve lock, all controls and seeds.
#define main classic_main
#include "classic.cpp"
#undef main
#include <thread>
#include <sstream>
#include <mutex>
#include <atomic>
struct Control {
 U tag[2]={EMPTY,EMPTY}; uint32_t rng=0; int next=0;
 bool access(U line,int p){
  if(tag[0]==line||tag[1]==line){next=(tag[0]==line);return false;}
  bool first=tag[0]==EMPTY;
  int w=first?0:tag[1]==EMPTY?1:next;
  tag[w]=line; rng=draw(rng); next=first||int(rng%1024)<p?1-w:w;
  return true;
 }
};
struct Job{string stage,name,path;};
string check(const Job& j){
 auto input=load(j.path);
 ostringstream out;
 for(int p:{148,0,32,128,256,1024}){
  for(uint32_t seed:{2202u,1234567u,314159265u,424242u,987654321u,20261218u}){
   if(p!=148 && (seed==424242u||seed==987654321u||seed==20261218u))continue;
   if((p==0||p==1024)&&seed!=2202u)continue;
   Control l1[16],lru[16]; MFU bottom[16]; BIP top[16];
   for(auto& g:l1)g.rng=seed;
   for(auto& g:top)g.rng=seed;
   U n1=0,n2=0,l=0;
   for(U b:input){
    bool m;
    if(p==148){U old; m=top[b%16].access(b,old);}
    else m=l1[b%16].access(b,p);
    if(!m)continue;
    ++n1; U v=b/64; bool e;
    n2+=bottom[v%16].access(v,e);
    l+=lru[v%16].access(v,1024);
   }
   out<<j.stage<<','<<j.name<<','<<p<<','<<seed<<','<<input.size()<<','<<n1<<','<<n2<<','<<l<<'\n';
  }
 }
 return out.str();
}
int main(int argc,char** argv)try{
 require(argc==3,"classic_check manifest.txt threads");
 ifstream in(argv[1]);require(bool(in),"missing manifest");
 vector<Job> jobs;Job j;
 while(in>>j.stage>>j.name>>j.path)jobs.push_back(j);
 require(in.eof()&&jobs.size(),"manifest error");
 atomic<size_t> i{0};vector<thread> worker;
 vector<string> answers(jobs.size());
 for(int k=0;k<stoi(argv[2]);k++)worker.emplace_back([&]{
  for(size_t n;(n=i.fetch_add(1))<jobs.size();){
   answers[n]=check(jobs[n]);
   if(n%25==0)cerr<<"case "<<n+1<<"/"<<jobs.size()<<endl;
  }
 });
 for(auto& t:worker)t.join();
 cout<<"stage,program,threshold,seed,N1,M1,M2_MFU,M2_LRU\n";
 for(auto& v:answers){require(!v.empty(),"empty");cout<<v;}
 return 0;
}catch(const exception& e){cerr<<e.what()<<'\n';return 1;}

