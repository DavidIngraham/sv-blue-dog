// Rebuild each signal as a minimum-cost tree in the free space of
// the other nets. Keep the original if reconstruction fails or costs more.
// Read routes.in on stdin and an already connected route file as argv[1].
#define WIND_REFINE
#include "../layout/wind_route.cpp"
int avoid[2*N],role[512];
int score_cell(int n){return n<2*N?avoid[n]:0;}
#include <set>
#include <fstream>
#include <sstream>
#include <map>
struct Tree {
    set<int> cells;
    int price=0;
    string segments;
    void mark(int dir){for(int n:cells)occupy(n,dir,occ);}
    void add(int net,int layer,int a,int b){
        ostringstream row;
        row<<net<<" "<<layer<<" "<<x(a)*.05<<" "<<y(a)*.05<<" "<<x(b)*.05<<" "<<y(b)*.05<<"\n";
        segments+=row.str();
        if(layer==2){cells.insert(2*N+a);price+=920;return;}
        price+=int(round(10*hypot(x(a)-x(b),y(a)-y(b))))+30;
        int dx=x(b)-x(a),dy=y(b)-y(a);
        int step=(dx>0)-(dx<0)+W*((dy>0)-(dy<0));
        for(int i=a;;i+=step){
            cells.insert(i+layer*N);
            if(i==b)break;
        }
    }
};
map<int,Tree> routes;
map<int,set<int>> pads;
bool grow(int id,Tree &tree,set<int> remaining,int root){
    vector<int> front{root};
    remaining.erase(root);
    while(!remaining.empty()){
        iteration++;
        priority_queue<pair<int,int>,vector<pair<int,int>>,greater<pair<int,int>>> queue;
        auto push=[&](int n,int g,int prev){
            g+=score_cell(n);
            if(occ[n]||!clear_of(copper[n],id)||(visited[n]==iteration&&cost[n]<=g))return;
            visited[n]=iteration;cost[n]=g;parent[n]=prev;
            queue.emplace(g,n);
        };
        for(int n:front)push(n,0,-1);
        int tip=-1;
        while(!queue.empty()){
            auto [g,n]=queue.top();queue.pop();
            if(cost[n]!=g)continue;
            if(remaining.count(n)){tip=n;break;}
            for(int d:{1,-1,W,-W,W+1,W-1,-W+1,-W-1}){
                int m=n+d,dx=x(m)-400,dy=y(m)-400;
                if(dx*dx+dy*dy>388*388)continue;
                push(m,g+((abs(d)==1||abs(d)==W)?10:14)+
                  ((parent[n]!=-1&&n-parent[n]!=d)?39:0),n);
            }
            int v=n%N;
            if(!occ[2*N+v]&&clear_of(drill[v],id)&&!local[2*N+v])
                push(n<N?n+N:n-N,g+875,n);
        }
        if(tip<0)return false;
        remaining.erase(tip);
        int n=tip;
        while(parent[n]!=-1){
            int a=n,d=parent[n]-n;
            do{front.push_back(n);n=parent[n];}while(parent[n]!=-1&&parent[n]-n==d);
            if(abs(d)==N){
                if(local[2*N+n%N])return false;
                tree.add(id,2,n%N,0);
                occupy(2*N+n%N,1,local);
            }else tree.add(id,a/N,a%N,n%N);
        }
    }
    return true;
}
int main(int argc,char **argv){
    if(argc!=2)return 1;
    initialize();
    int id,l;double a,b,c,d;string s;
    while(cin>>id>>l>>a>>b>>c>>d>>s){
        if(l<3)obstacle(id,l,a,b,c,d,true);
        if(l==3){
            static const set<string> tx={"/PWMA","/PWMB","/DRIVE_A","/DRIVE_B","/OUTP","/OUTM","/TXP","/TXM"};
            static const set<string> rx={"/MUX_A","/MUX_B","/MUX_A2","/MUX_B2","/CA","/CB","/CA2","/CB2","/PLUS","/MINUS","/PLUS2","/MINUS2","/G1","/G12","/REF"};
            role[id]=tx.count(s)?1:rx.count(s)?-1:0;
            pads[id].insert(grid(a)+W*grid(b));
            pads[id].insert(grid(c)+W*grid(d));
        }
    }
    ifstream old(argv[1]);
    while(old>>id>>l>>a>>b>>c>>d)routes[id].add(id,l,grid(a)+W*grid(b),grid(c)+W*grid(d));
    if(routes.empty())return 2;
    for(auto &[k,t]:routes)t.mark(1);
    for(int pass=0;pass<6;pass++)for(auto &[k,p]:pads){
        if(pass>=3 && !role[k])continue;
        fill(avoid,avoid+2*N,0);
        if(pass>=3)for(auto &[other,t]:routes)if(role[other]==-role[k]){
            for(int n:t.cells)if(n<2*N)
                for(int i=-11;i<=11;i++)for(int j=-11;j<=11;j++)
                    if(i*i+j*j<=121)avoid[n+i+j*W]=65;
        }
        auto score=[](Tree &t){int result=t.price;for(int n:t.cells)result+=score_cell(n);return result;};
        Tree &base=routes.at(k);
        base.mark(-1);
        Tree trial;
        bool ok=grow(k,trial,p,pass%2?*p.rbegin():*p.begin());
        for(int n:trial.cells)if(n>=2*N)occupy(n,-1,local);
        if(ok&&score(trial)<score(base))base=move(trial);
        base.mark(1);
    }
    for(auto &[k,t]:routes)cout<<t.segments;
}

