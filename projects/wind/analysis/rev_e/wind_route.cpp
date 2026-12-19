// Two-surface routing for the round W1 bench PCB. Adapted from the Blue Dog
// ethernet_route search. Input in mm: net, type (0 land, 2 PTH, 3 trace,
// 4 plane escape), x, y, width/target x, height/target y, net label.
// Output: net, layer (0 front, 1 rear, 2 drilled), start and end coordinates.
// Keep each plated drill clear of SMD paste including on its own net.
#include <algorithm>
#include <cmath>
#include <iostream>
#include <fstream>
#include <queue>
#include <tuple>
#include <vector>
using namespace std;
constexpr int W=801, N=W*W;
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
        if(gap<.14999)for(int side:{0,1})if(layer==side||layer==2)
            reserve_cell(copper[i+side*N],net);
        if(gap<.32499)reserve_cell(drill[i],(land&&gap<.225)?-1:net);
    }
}
bool clear_of(int c,int net){return c==0||c==net;}
// Occupancy masks are rebuilt per net. A conflict adds a persistent
// penalty at the affected track or drill site until both nets clear.
int branch[2*N],round_no;
int occ[3*N],hist[3*N],local[3*N],penalty;
struct Job {int start,finish;bool plane;string label;vector<int> path;};
vector<Job> jobs[512];
vector<int> order;
vector<int> mask[2];
void occupy(int i,int amount,int *map){
    bool via=i>=2*N;
    for(int a:mask[via])map[i+a-((i/N==1&&a>N)?N:0)]+=amount;
}
void route(int net, Job &j){
    int start=j.start,finish=j.finish; bool plane=j.plane;
    ++iteration;
    using Entry=tuple<int,int,int>;
    priority_queue<Entry,vector<Entry>,greater<Entry>> q;
    auto push=[&](int n,int g,int prev){
        if(prev>=0){
            if(branch[n]&&round_no>=38&&abs(n-prev)!=N)g=cost[prev]+1;
            g+=(occ[n]?penalty:0)+hist[n];
            if(abs(n-prev)==N){
                int v=2*N+n%N;
                g+=(occ[v]?penalty*8:0)+hist[v];
            }
        }
        if(!clear_of(copper[n],net)||(visited[n]==iteration&&cost[n]<=g))return;
        int dx=abs(x(n)-x(finish)),dy=abs(y(n)-y(finish));
        visited[n]=iteration;cost[n]=g;parent[n]=prev;
        q.emplace(g+(plane?0:max(dx,dy)*14+min(dx,dy)*5+(n/N!=finish/N?620:0)),g,n);
    };
#ifdef WIND_G
    static int settled[2*N];
#endif
    if(!plane && start<N && plated[start]==net)start+=N;
    if(!plane && finish<N && plated[finish]==net)finish+=N;
    push(start,0,-1);
    int end=-1;
    while(!q.empty()){
        auto [f,g,n]=q.top();q.pop();
        if(n>=2*N){end=n-2*N;break;}
        if(g!=cost[n])continue;
#ifdef WIND_G
        if(settled[n]==iteration)continue;
        settled[n]=iteration;
#endif
        int v=2*N+n%N;
        bool via=clear_of(drill[n%N],net) && (!local[v]||plated[n%N]==net);
        if(plane?via:n==finish){
            if(plane && plated[n%N]!=net && (occ[v]||hist[v])){
                q.emplace(g+penalty*8*!!occ[v]+hist[v],g,n+2*N);
            }else {end=n;break;}
        }
        for(int d:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
            int i=n+d;
            int dx=x(i)-400,dy=y(i)-400;
            if(dx*dx+dy*dy>388*388) continue;
            
            push(i,g+((abs(d)==1||abs(d)==W)?10:14)+
                ((parent[n]!=-1&&n-parent[n]!=d)?44:0),n);
        }
        if(!plane&&via)push(n<N?n+N:n-N,g+(plated[n%N]==net?5:610),n);
    }

    if(end<0){cerr<<"No escape "<<j.label<<endl;exit(1);}
    j.path.clear();
    auto drill_at=[&](int n){
        if(plated[n%N]==net)return;
        plated[n%N]=net;
        j.path.push_back(n%N+2*N);
        occupy(n%N+2*N,1,local);
    };
    if(plane)drill_at(end);
    for(int n=end;n>=0;n=parent[n]){
        j.path.push_back(n);
        if(parent[n]>=0&&abs(parent[n]-n)==N)drill_at(n);
    }
}
void output(Job &j,int net){
    vector<int> p;
    for(int n:j.path){
        if(n>=2*N)cout<<net<<" 2 "<<x(n)*.05<<" "<<y(n)*.05<<" 0 0\n";
        else p.push_back(n);
    }
    for(int k=1;k<(int)p.size();k++){
        int a=p[k-1],d=p[k]-a;
        if(abs(d)==N)continue;
        while(k+1<(int)p.size()&&p[k+1]-p[k]==d)k++;
        int b=p[k];
        cout<<net<<" "<<a/N<<" "<<x(a)*.05<<" "<<y(a)*.05<<" "<<x(b)*.05<<" "<<y(b)*.05<<"\n";
    }
}
void initialize(){
    for(int i=0;i<N;i++)if(hypot(x(i)-400,y(i)-400)>384)drill[i]=-1;
    for(int u=-11;u<=11;u++)for(int v=-11;v<=11;v++){
        int d=u*u+v*v,a=u+v*W;
        if(d<16)mask[0].push_back(a);
        if(d<57){
            mask[0].push_back(a+2*N);
            mask[1].push_back(a-N);mask[1].push_back(a-2*N);
        }
        if(d<121)mask[1].push_back(a);
    }
}
#ifndef WIND_REFINE
int main(){
    initialize();
    int id,l;double a,b,c,d;string s;
    while(cin>>id>>l>>a>>b>>c>>d>>s){
        if(l<3)obstacle(id,l,a,b,c,d,true);
        else{
            if(jobs[id].empty())order.push_back(id);
            // Rear fixture pads use bit 3 at the start and bit 4 at the finish.
            jobs[id].push_back({grid(a)+W*grid(b)+((l&8)?N:0),
                                grid(c)+W*grid(d)+((l&16)?N:0),(l&7)==4,s,{}});
        }
    }
#ifdef WIND_G
    // The central header constricts the fanout. Keep the search history
    // across more passes so adjacent trees can negotiate their escapes.
    constexpr int passes=3200;
    int best=1000000;
#else
    constexpr int passes=600;
#endif
    for(int pass=0;pass<passes;pass++){
        round_no=pass;
        penalty=min(1100,42+pass*8);
        if(pass>45&&pass%30==0)reverse(order.begin(),order.end());
        int conflicts=0;
        for(int id:order){
            auto &group=jobs[id];
            for(auto &j:group)for(int n:j.path)occupy(n,-1,occ);
            bool dirty=false;
            for(auto &j:group)for(int n:j.path)if(occ[n]){
                dirty=true;conflicts++;
                hist[n]+=n>=2*N?555:105;
                for(int a=-2;a<=2;a++)for(int b=-2;b<=2;b++)
                    hist[n+a+W*b]+=n>=2*N?41:7;
                if(pass>100&&pass%20==0)cerr<<j.label<<"@"<<x(n)<<","<<y(n)<<" ";
            }
            if(!pass||dirty||pass==38||pass==110){
                for(auto &j:group){
                    route(id,j);
                    if(!j.plane)for(int n:j.path)if(n<2*N)branch[n]=1;
                }
                for(auto &j:group)for(int n:j.path)if(n<2*N)branch[n]=0;
                for(auto &j:group)for(int n:j.path)if(n>=2*N){
                    plated[n%N]=0;occupy(n,-1,local);
                }
            }
            for(auto &j:group)for(int n:j.path)occupy(n,1,occ);
        }
        cerr<<pass<<" overlaps "<<conflicts<<endl;
#ifdef WIND_G
        if(pass && conflicts && conflicts<best && conflicts<100){
            // A partial route is diagnostic only and never goes to stdout.
            best=conflicts;
            ofstream trial("candidate.out");
            auto saved=cout.rdbuf(trial.rdbuf());
            for(int k:order)for(auto &j:jobs[k])output(j,k);
            cout.rdbuf(saved);
        }
#endif
        if(pass&&!conflicts){
            for(int id:order)for(auto &j:jobs[id])output(j,id);
            return 0;
        }
    }
    return 1;
}

#endif
