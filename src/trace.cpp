// Lossless extraction of the marked data region, and independent whole-process CG replay.
#include <array>
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <charconv>
using namespace std;
using U=uint64_t;
struct LRU {
 vector<array<U,8>> set;
 explicit LRU(int n):set(n){for(auto &s:set)s.fill(UINT64_MAX);}
 bool miss(U b){
  auto &s=set[b&(set.size()-1)];unsigned i=0;
  while(i<8 && s[i]!=b)++i;
  bool absent=i==8;
  for(i=min(i,7u);i;i--)s[i]=s[i-1];
  s[0]=b;
  return absent;
 }
};
struct Check {
 LRU i1{64},d1{64},ll{512}; U events[9]={};U crossing=0,modifies=0;
 void access(char op,U addr,int bytes,bool unified){
  bool instr=op=='I';int idx=instr?0:(op=='S'?6:3);
  events[idx]++;modifies+=op=='M';
  U b=addr/64,last=(addr+bytes-1)/64;
  if(b!=last)crossing++;
  bool miss=false,lower=false;
  for(U j=b;j<=last;++j)miss|=(instr?i1:d1).miss(j);
  if(miss){
   events[idx+1]++;
   if(!instr || unified)for(U j=b;j<=last;++j)lower|=ll.miss(j);
   if(lower)events[idx+2]++;
  }
 }
};
int main(int argc,char**argv)try{
 if(argc!=3)throw runtime_error("trace DIRECTORY OUTPUT.trace");
 string dir=string(argv[1])+"/";ifstream sym(dir+"symbols.txt");
 U start=0,end=0;string s;
 while(getline(sym,s)){
  istringstream a(s);U val;string ty,n;
  if(a>>hex>>val>>ty>>n){if(n=="p3_begin")start=val;if(n=="p3_end")end=val;}
 }
 if(!start || !end || start==end) throw runtime_error("missing markers");
 ifstream in(dir+"lackey.raw");ofstream out(argv[2],ios::binary);
 Check shared,data;int phase=0;U count=0,insns=0;bool complete=false;
 while(getline(in,s)){
  if(s.rfind("==",0)==0){if(s.find("Exit code:       0")!=string::npos)complete=true;continue;}
  if(s.empty())continue;
  size_t k=s.find_first_not_of(" \t");if(k==string::npos)continue;
  char op=s[k];if(string("ILSM").find(op)==string::npos)throw runtime_error("bad op "+s);
  k=s.find_first_not_of(" \t",k+1);
  U addr=0;int n=0;auto x=from_chars(s.data()+k,s.data()+s.size(),addr,16);
  if(x.ec!=errc{}||x.ptr==s.data()+s.size()||*x.ptr!=',')throw runtime_error(s);
  auto y=from_chars(x.ptr+1,s.data()+s.size(),n);
  if(y.ec!=errc{}||n<=0||addr>UINT64_MAX-U(n-1))throw runtime_error(s);
  shared.access(op,addr,n,true);data.access(op,addr,n,false);
  if(op=='S'&&addr==start){if(phase!=0)throw runtime_error("duplicate start");phase=1;continue;}
  if(op=='S'&&addr==end){if(phase!=1)throw runtime_error("misplaced end");phase=2;continue;}
  if(phase==1){
   if(op=='I'){insns++;continue;}
   count++;out<<s<<'\n';
  }
 }
 out.close();
 if(!out||phase!=2||count==0||!complete)throw runtime_error("incomplete collection");
 cout<<count<<','<<insns<<','<<shared.crossing<<','<<shared.modifies;
 for(auto c:shared.events)cout<<','<<c;
 cout<<','<<data.events[5]+data.events[8]<<'\n';
}catch(exception &e){cerr<<e.what()<<'\n';return 1;}
