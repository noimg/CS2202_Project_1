// Compare two complete cache designs on the same chronological requests.
#define main classic_replay_entry
#include "classic.cpp"
#undef main
#include <iomanip>
struct TwoWayLRU {
 U tag[2]={EMPTY,EMPTY};
 int next=0;
 bool access(U x){
  int w=(tag[0]==x)?0:(tag[1]==x)?1:-1;
  const bool miss=w<0;
  if(miss){
   w=(tag[0]==EMPTY)?0:(tag[1]==EMPTY)?1:next;
   tag[w]=x;
  }
  next=1-w;
  return miss;
 }
};
static double elapsed(U n,U m1,U m2,int runs){
 return .209934+(.613210*m1+100.*m2)/(n*runs);
}
int main(int argc,char**argv)try{
 require(argc>1,"compare files.trace ...");
 cout<<fixed<<setprecision(10);
 cout<<"program,N1,LRU_M1,LRU_M2,BIP_MFU_M1_mean,BIP_MFU_M2_mean,LRU_LRU_ns,BIP_MFU_ns,reduction_pct\n";
 double a=0,b=0;
 for(int j=1;j<argc;++j){
  string path=argv[j],name=path.substr(path.find_last_of("/\\")+1);
  if(name.size()>=6&&name.substr(name.size()-6)==".trace") name.resize(name.size()-6);
  vector<U> data=load(path);TwoWayLRU up[16],down[16];U m=0,h=0,u=0,d=0;
  for(U line:data)if(up[line%16].access(line)){
   ++m;const U page=line/64;h+=down[page%16].access(page);
  }
  for(uint32_t seed:{2202u,1234567u,314159265u}){
   BIP l1[16];MFU l2[16];for(auto& g:l1)g.rng=seed;
   for(U line:data){
    U old;
    if(l1[line%16].access(line,old)){
     ++u;const U page=line/64;bool ev;d+=l2[page%16].access(page,ev);
    }
   }
  }
  double base=elapsed(data.size(),m,h,1),design=elapsed(data.size(),u,d,3);
  cout<<name<<','<<data.size()<<','<<m<<','<<h<<','<<u/3.<<','<<d/3.<<','<<base<<','<<design<<','<<100*(1-design/base)<<'\n';
  a+=base;b+=design;
 }
 cout<<"mean,,,,,,"<<a/(argc-1)<<','<<b/(argc-1)<<','<<100*(1-b/a)<<'\n';
 return 0;
}catch(const exception& e){cerr<<e.what()<<'\n';return 1;}

