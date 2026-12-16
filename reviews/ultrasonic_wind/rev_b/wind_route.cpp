// Two-surface routing for the round W1 bench PCB. Adapted from the Blue Dog
// ethernet_route search. Input in mm: net, type (0 land, 2 PTH, 3 trace,
// 4 plane escape), x, y, width/target x, height/target y, net label.
// Output: net, layer (0 front, 1 rear, 2 drilled), start and end coordinates.
// Keep each plated drill clear of SMD paste including on its own net.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <queue>
#include <tuple>
#include <vector>
using namespace std;
constexpr int W=1201, N=W*W;
int copper[2*N], drill[N], plated[N], cost[2*N], parent[2*N], visited[2*N], iteration;
int grid(double a){return lround(a*20);}
int x(int i){return i%W;}
int y(int i){return (i%N)/W;}
void reserve_cell(int &cell,int net){
    if(!cell)cell=net;
    else if(cell!=net)cell=-1;
}
void obstacle(int net,int layer,double cx,double cy,double w,double h,bool land){
    for(int a=max(0,grid(cx-w/2-.8));a<=min(W-1,grid(cx+w/2+.8));a++)
    for(int b=max(0,grid(cy-h/2-.8));b<=min(W-1,grid(cy+h/2+.8));b++){
        int i=a+b*W;
        double gap=hypot(max(0.,abs(a*.05-cx)-w/2),max(0.,abs(b*.05-cy)-h/2));
        if(gap<.18999)for(int side:{0,1})if(layer==side||layer==2)
            reserve_cell(copper[i+side*N],net);
        if(gap<.3549)reserve_cell(drill[i],(land&&gap<.29)?-1:net);
    }
}
bool clear_of(int c,int net){return c==0||c==net;}
bool route(int net,int start,int finish,bool plane){
    ++iteration;
    using Entry=tuple<int,int,int>;
    priority_queue<Entry,vector<Entry>,greater<Entry>> q;
    auto push=[&](int n,int g,int prev){
        if(!clear_of(copper[n],net)||(visited[n]==iteration&&cost[n]<=g))return;
        int dx=abs(x(n)-x(finish)),dy=abs(y(n)-y(finish));
        visited[n]=iteration;cost[n]=g;parent[n]=prev;
        q.emplace(g+(plane?0:max(dx,dy)*11+min(dx,dy)*4+(n/N!=finish/N?620:0)),g,n);
    };
    if(!plane && plated[start]==net)start+=N;
    if(!plane && plated[finish]==net)finish+=N;
    push(start,0,-1);
    while(!q.empty()){
        auto [f,g,n]=q.top();q.pop();
        if(g!=cost[n])continue;
        bool via=clear_of(drill[n%N],net) || plated[n%N]==net;
        if(plane?via:n==finish){
            auto add_via=[&](int i){
                if(plated[i%N]==net)return;
                plated[i%N]=net;
                cout<<net<<" 2 "<<x(i)*.05<<" "<<y(i)*.05<<" 0 0\n";
                obstacle(net,2,x(i)*.05,y(i)*.05,.45,.45,true);
            };
            if(plane)add_via(n);
            while(n!=start){
                int a=n,d=parent[n]-n;
                do{n=parent[n];}while(n!=start&&parent[n]-n==d);
                if(abs(d)==N)add_via(a);
                else{
                    cout<<net<<" "<<a/N<<" "<<x(a)*.05<<" "<<y(a)*.05<<" "<<x(n)*.05<<" "<<y(n)*.05<<"\n";
                    for(int i=a;i!=n+d;i+=d)obstacle(net,i/N,x(i)*.05,y(i)*.05,.125,.125,false);
                }
            }
            return true;
        }
        for(int d:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
            int i=n+d;
            int dx=x(i)-600,dy=y(i)-600;
            if(dx*dx+dy*dy>588*588) continue;
            if(!plane && g>20000)continue;
            push(i,g+((abs(d)==1||abs(d)==W)?10:14)+
                ((parent[n]!=-1&&n-parent[n]!=d)?44:0),n);
        }
        if(!plane&&via)push(n<N?n+N:n-N,g+780,n);
    }
    return false;
}
int main(){
    for(int i=0;i<N;i++)if(hypot(x(i)-600,y(i)-600)>584)drill[i]=-1;
    int id,l,failed=0; double a,b,c,d; string s;
    while(cin>>id>>l>>a>>b>>c>>d>>s){
        if(l<3)obstacle(id,l,a,b,c,d,true);
        else if(l==5){
            int i=grid(a)+W*grid(b);
            if(!clear_of(drill[i],id))cerr<<"Via clash "<<s<<"\n";
            plated[i]=id;
            cout<<id<<" 2 "<<a<<" "<<b<<" 0 0\n";
            obstacle(id,2,a,b,.45,.45,true);
        }
        else if(!route(id,grid(a)+W*grid(b),grid(c)+W*grid(d),l==4)){
            cerr<<"Blocked "<<s<<" "<<a<<","<<b<<" -> "<<c<<","<<d<<"\n";
            failed++;
        }
    }
    return failed!=0;
}
