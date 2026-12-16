// Two-surface escape router for E1. Coordinates in mm, grid in 50 um units.
// Input is a list of copper obstacles followed by endpoint pairs or plane escapes.
#include<bits/stdc++.h>
using namespace std;
const int W=1800,H=1740,N=W*H;
int occ[2*N],hole[N],distn[2*N],prevn[2*N],seen[2*N],serial;
int idx(double a){return lround(20*a);}
int X(int n){return n%W;}
int Y(int n){return n%N/W;}
void mark(int& k,int id){if(k==0)k=id;else if(k!=id)k=-1;}
void rect(int id,int l,double x,double y,double w,double h,bool pad){
 for(int i=max(0,idx(x-w/2-.72));i<=min(W-1,idx(x+w/2+.72));i++)
 for(int j=max(0,idx(y-h/2-.72));j<=min(H-1,idx(y+h/2+.72));j++){
 int k=i+j*W;
 double d=hypot(max(0.,abs(i*.05-x)-w*.5),max(0.,abs(j*.05-y)-h*.5));
 if(d<.2249) for(int m=0;m<2;m++)if(l==m||l==2)mark(occ[k+m*N],id);
 if(d<.405)mark(hole[k],(pad&&d<.32)?-1:id);
 }}
bool ok(int v,int id){return v==0||v==id;}
void route(int id,int st,int en,bool plane,string name){
 ++serial;
 using T=tuple<int,int,int>;
 priority_queue<T,vector<T>,greater<T>> q;
 auto put=[&](int n,int g,int pr){
 if(!ok(occ[n],id)||(seen[n]==serial&&distn[n]<=g))return;
 int dx=abs(X(n)-X(en)),dy=abs(Y(n)-Y(en));
 seen[n]=serial;distn[n]=g;prevn[n]=pr;
 q.emplace(g+(plane?0:(max(dx,dy)*11+4*min(dx,dy))),g,n);
 };
 put(st,0,-1);
 while(!q.empty()){
 auto [f,g,n]=q.top();q.pop();if(g!=distn[n])continue;
 bool via=ok(hole[n%N],id);
 if((plane&&via)||(!plane&&n==en)){
 auto drill=[&](int k){cout<<id<<" 2 "<<X(k)*.05<<" "<<Y(k)*.05<<" 0 0\n";
 rect(id,2,X(k)*.05,Y(k)*.05,.5,.5,true);};
 if(plane)drill(n);
 while(n!=st){
 int a=n,d=prevn[n]-n;
 do{n=prevn[n];}while(n!=st&&prevn[n]-n==d);
 if(abs(d)==N)drill(a);
 else{
 cout<<id<<" "<<a/N<<" "<<X(a)*.05<<" "<<Y(a)*.05<<" "<<X(n)*.05<<" "<<Y(n)*.05<<"\n";
 for(int k=a;k!=n+d;k+=d)rect(id,k/N,X(k)*.05,Y(k)*.05,.15,.15,false);
 }}
 return;}
 for(int d:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
 int a=n+d;if(X(a)<14||Y(a)<14||X(a)>1666||Y(a)>1626)continue;
 put(a,g+((abs(d)==1||abs(d)==W)?10:14)+((prevn[n]!=-1&&n-prevn[n]!=d)?28:0),n);}
 if(!plane&&via)put(n<N?n+N:n-N,g+850,n);
 }
 cerr<<"blocked "<<name<<" "<<X(st)*.05<<" "<<Y(st)*.05<<" to "<<X(en)*.05<<" "<<Y(en)*.05<<"\n";
}
int main(){
 int i,l;double x,y,u,v;string s;
 while(cin>>i>>l>>x>>y>>u>>v>>s){
 if(l<3)rect(i,l,x,y,u,v,true);
 else route(i,idx(x)+W*idx(y),idx(u)+W*idx(v),l==4,s);
 }}

