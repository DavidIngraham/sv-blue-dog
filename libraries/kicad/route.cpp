// PD1 routing study, KiCad pad envelope input in mm. Use a 125 um lattice
// with eight directions, separate via exclusion and a continuous In1 return.
// A segment is committed only after the whole path clears other nets.
#include <bits/stdc++.h>
using namespace std;
#ifdef SERVO
constexpr int X=1000,Y=600,N=X*Y,L=4;
constexpr bool servo=true;
#else
constexpr int X=752,Y=800,N=X*Y,L=4;
constexpr bool servo=false;
#endif
constexpr int scale=servo?20:8;
constexpr double pitch=1./scale;
struct Clearance {
    float first=4,second=4;
    int a=-1,b=-1;
    void put(float d,int id) {
        if(id==a){ first=min(first,d);return; }
        if(d<first){second=first;b=a;first=d;a=id;}
        else if(d<second){second=d;b=id;}
    }
    float get(int id)const{return id==a?second:first;}
};
struct Pad {int node; double size; bool hole; string ref;};
struct Task {int id; Pad from,to; double width,order;};
vector<Clearance> grid(N*L);
vector<float> via(N,4);
vector<int> dista(N*L,INT_MAX),prevn(N*L),seen;
map<string,int> names;
map<int,vector<Pad>> pads;
vector<string> nets;
ofstream output("tracks.txt");
int offsets[]={1,X+1,X,X-1,-1,-X-1,-X,1-X};
void block(int id,double u,double v,double a,double b,double radius,int z,bool all,bool pad=false){
    int reach=int(scale*(max(a,b)+radius+1.6))+1;
    for(int j=max(0,int(v*scale)-reach);j<=min(Y-1,int(v*scale)+reach);j++)
    for(int i=max(0,int(u*scale)-reach);i<=min(X-1,int(u*scale)+reach);i++){
        int m=j*X+i;
        float d=hypot(max(0.,abs(i*pitch-u)-a),max(0.,abs(j*pitch-v)-b))-radius;
        if(pad)via[m]=min(via[m],d);
        if(all)for(int k=0;k<L;k++)grid[m+k*N].put(d,id);
        else grid[m+z*N].put(d,id);
    }
}
int dx(int p){return p%X;}
int dy(int p){return p%N/X;}
int length(int p,int q){int x=abs(dx(p)-dx(q)),y=abs(dy(p)-dy(q));return 10*max(x,y)+4*min(x,y);}
int vias=0;
bool route(Task t,double w,int attempt){
    int id=t.id,start=t.from.node,target=t.to.node;
    bool ground=nets[id]=="GND"&&attempt!=3;
    double vd=w>.54?.8:(servo?.55:.50);
    double lim=w/2+(servo?.208:.17);
    using Entry=pair<int,int>;
    priority_queue<Entry,vector<Entry>,greater<Entry>> pq;
    auto add=[&](int p,int v,int back){
        if(v>=dista[p])return;
        if(dista[p]==INT_MAX)seen.push_back(p);
        dista[p]=v;prevn[p]=back;
        int h=ground?0:length(p,target);
        pq.push({v+int(h*(attempt?1.15:1.36)),p});
    };
    for(int p:seen)dista[p]=INT_MAX;
    seen.clear();
    bool rear=servo&&t.from.ref.find("B_")==0;
    bool rearTarget=servo&&t.to.ref.find("B_")==0;
    for(int z=rear?L-1:0;z<(t.from.hole||rear?L:1);z++)if(grid[start+z*N].get(id)>=lim)add(start+z*N,0,-1);
    int end=-1;
    int budget=ground?15000:(servo?1450000:480000);
    if(!ground && !t.to.hole && grid[target+(rearTarget?(L-1)*N:0)].get(id)<lim)return false;
    while(!pq.empty() && budget-->0){
        auto [score,p]=pq.top();pq.pop();
        int z=p/N,q=p%N,cost=dista[p];
        if(!ground&&q==target&&(z==(rearTarget?L-1:0)||t.to.hole)){end=p;break;}
        if(via[q]>=vd/2+.025 || (attempt==2 && (q==start||q==target))){
            bool ok=true;
            for(int l=0;l<L;l++)if(grid[q+l*N].get(id)<vd/2+(servo?.21:.166)){ok=false;break;}
            if(ok){
                if(ground){end=p;break;}
                for(int l=0;l<L;l++)if(l!=z)add(q+l*N,cost+(w>.5?780:390),p);
            }
        }
        for(int d=0;d<8;d++){
            int next=p+offsets[d];
            if(dx(next)<scale*(servo?1.:1.5)||dx(next)>X-scale*(servo?1.:1.5)||dy(next)<scale*(servo?1.:1.5)||dy(next)>Y-scale*(servo?1.:1.5))continue;
            float gap=grid[next].get(id);
            if(gap<lim)continue;
            int turn=prevn[p]>=0 && prevn[p]/N==z && (p-prevn[p]!=offsets[d])?26:0;
            int v=cost+(d%2?14:10)+turn+(z>0?1:0)+(gap<lim+.08?3:0);
            add(next,v,p);
        }
    }
    if(end<0)return false;
    auto emit=[&](string z,int p,int q,double mm){
        output<<nets[id]<<" "<<z<<" "<<dx(p)*pitch<<" "<<dy(p)*pitch<<" "<<dx(q)*pitch<<" "<<dy(q)*pitch<<" "<<mm<<"\n";
    };
    auto drill=[&](int p){emit("v",p,p,vd);vias++;block(id,dx(p)*pitch,dy(p)*pitch,0,0,vd/2,0,true,true);};
    if(ground)drill(end);
    for(int p=end;prevn[p]>=0;){
        int q=prevn[p],step=q-p;
        if(p/N!=q/N){drill(p);p=q;continue;}
        block(id,dx(p)*pitch,dy(p)*pitch,0,0,w/2,p/N,false);
        for(;;){
            block(id,dx(q)*pitch,dy(q)*pitch,0,0,w/2,p/N,false);
            if(prevn[q]<0||prevn[q]-q!=step)break;
            q=prevn[q];
        }
        emit(to_string(p/N),p,q,w);
        p=q;
    }
    return true;
}
double width(string n){
    if(n=="BANK"||n=="PV_SUM"||n=="PV_LINK"||n=="PV_MID"||n=="PV_IN"||n=="BUCK_IN"||n=="BOOST_OUT"||n=="SW_A"||n=="SW_B"||n=="ESC"||n=="ESC_SW"||n=="S41")return 1.5;
    if(n=="BAT_CHG"||n=="SW40"||n=="SW41"||n=="AXIS_4S"||n=="VM_SW"||n=="VM"||n=="S50"||n=="S52")return 1.;
    if(n=="AON_3V3"||n=="CORE11"||n=="LX"||n=="SW_PS"||n=="REGN"||n=="GL_A"||n=="GL_B"||n=="GH_A"||n=="GH_B")return .28;
    if(n=="HOST5"||n=="NAV3"||n=="MAST5"||n=="BUS5"||n=="BUS3"||n=="LAB12"||n=="LAB_F"||n=="LAB_RTN"||n=="LAB_IN"||regex_match(n,regex("[PS][1-4][PNF]|S[45][0-9]")))return .6;
    return .16;
}
int main(){
    ifstream input("pads.txt");
    string n,r;
    double x,y,a,b;int h;
    while(input>>n>>r>>x>>y>>a>>b>>h){
        if(!names.count(n)){names[n]=nets.size();nets.push_back(n);}
        int id=names[n]; if(r=="C209.2")b+=.24;
        block(id,x,y,a/2,b/2,0,servo&&(r.find("B_")==0||r=="REAR")?L-1:0,h,true);
        if(servo){
            if(r=="U2.29"){
                for(double u:{x-1,x,x+1})for(double v:{y-3,y-1,y+1,y+3}){
                    block(id,u,v,0,0,.275,0,true,true);
                    output<<"GND v "<<u<<" "<<v<<" "<<u<<" "<<v<<" 0.55\n";
                }
                continue;
            }
            if(n!="BLOCK"&&n.find("unconnected-")!=0)
                pads[id].push_back({int(round(y*scale))*X+int(round(x*scale)),min(a,b),bool(h),r});
            continue;
        }
        if((r=="U3.9"||r=="U7.9") && a>1.)block(id,x,y,a/2,b/2,0,L-1,false,true);
        if(n=="BLOCK"||n.find("unconnected-")==0)continue;
        if((r=="U3.9"||r=="U7.9")&&!h)continue;
        pads[id].push_back({int(round(y*scale))*X+int(round(x*scale)),min(a,b),bool(h),r});
    }
    vector<Task> todo;
    // Filled, copper capped escapes on alternating sides of the land centre.
    if(servo)for(auto &[id,ps]:pads)for(auto &p:ps){
        string ref=p.ref.substr(0,p.ref.find('.'));
        if(regex_match(p.ref,regex("C18[.]1|C19[.]1|C25[.]1|C26[.]2|R18[.]1|R19[.]1|C21[.]1|U6[.]1"))){
            int q=p.node;
            bool clear=true;
            for(int k=0;k<L;k++)if(grid[q+N*k].get(id)<.49)clear=false;
            if(clear){
                block(id,dx(q)*pitch,dy(q)*pitch,0,0,.275,0,true,true);
                output<<nets[id]<<" v "<<dx(q)*pitch<<" "<<dy(q)*pitch<<" "<<dx(q)*pitch<<" "<<dy(q)*pitch<<" 0.55\n";
                p.hole=true;
            }
        }
        if(ref!="U1"&&ref!="U2"&&ref!="U4"&&ref!="U5")continue;
        int pin=stoi(p.ref.substr(p.ref.find('.')+1));
        if(ref=="U2"&&pin==29)continue;
        int dir=ref=="U1"&&((pin>12&&pin<=24)||pin>36)?X:1;
        for(int shift:{8,10,12,14,16,18,20,22,24,26,28,30,32,34,36}){
            int q=p.node+(pin%2?1:-1)*dir*shift;
            if(ref=="U2"){
                if(pin==12||pin==14)continue;
                q=p.node+(pin<=14?-1:1)*shift;
                if(pin>=5&&pin<=11){
                    if(shift!=(pin%2?22:32))continue;
                }else if(pin%2==0 && shift<34)continue;
            }
            bool ok=true;
            for(int k=0;k<L;k++)if(grid[q+N*k].get(id)<.49)ok=false;
            if(ref=="U1"&&pin==6)q=p.node-shift;
            for(int u=min(q,p.node);u<=max(q,p.node);u+=dir)if(grid[u].get(id)<.305)ok=false;
            if(!ok)continue;
            for(int u=min(q,p.node);u<=max(q,p.node);u+=dir)block(id,dx(u)*pitch,dy(u)*pitch,0,0,.1,0,false);
            block(id,dx(q)*pitch,dy(q)*pitch,0,0,.275,0,true,true);
            output<<nets[id]<<" 0 "<<dx(p.node)*pitch<<" "<<dy(p.node)*pitch<<" "<<dx(q)*pitch<<" "<<dy(q)*pitch<<" 0.2\n";
            output<<nets[id]<<" v "<<dx(q)*pitch<<" "<<dy(q)*pitch<<" "<<dx(q)*pitch<<" "<<dy(q)*pitch<<" 0.55\n";
            p.node=q;p.hole=true;
            break;
        }
    }
    // Escape the parallel processor pads under the package, leaving the
    // outside edge available for decoupling and short connections.
    if(!servo)for(auto &[id,ps]:pads)for(auto &p:ps){
        int start=p.node;
        int end=start;
        int pin=stoi(p.ref.substr(p.ref.find('.')+1));
        if(p.ref.find("U30.")==0 && nets[id]!="GND" && nets[id]!="AON_3V3"){
            if(pin<=16||(pin>=34&&pin<=46))end=start+(pin<=16?1:-1)*(pin%2?11:18);
            if(pin>=49&&pin<=60)end=start+X*(pin%2?11:18);
            if(pin>=17&&pin<=27)end=start-X*(pin%2?11:18);
        }
        if(p.ref.find("U7.")==0&&pin>=5&&pin<=7)end=start+(pin%2?7:14);
        if(p.ref=="U30.17")end+=X;
        if(p.ref=="U30.47")end=start-11;
        if(p.ref=="U30.12")end=start+18;
        if(p.ref=="U1.7"||p.ref=="U1.8")end=start+(pin%2?6:13);
        if(p.ref.find("U20.")==0){
            if(pin<=10)end=start-(pin%2?6:11);
            if(pin>=19&&pin<=28&&pin!=23&&pin!=24)end=start+(pin%2?5:10);
            if(pin==35||pin==36||pin==29||pin==33)end=start-X*(pin%2?6:11);
            if(pin==17)end=start+X*6;
        }
        if(end==start)continue;
        if(via[end]<.41 && p.ref.find("U20.")!=0)continue;
        if(grid[end].get(id)<.412)continue;
        int step=abs(start-end)>X?X:1;
        for(int i=min(start,end);i<=max(start,end);i+=step)block(id,dx(i)*pitch,dy(i)*pitch,0,0,.08,0,false);
        block(id,dx(end)*pitch,dy(end)*pitch,0,0,.25,0,true,true);
        output<<nets[id]<<" 0 "<<dx(start)*pitch<<" "<<dy(start)*pitch<<" "<<dx(end)*pitch<<" "<<dy(end)*pitch<<" 0.16\n";
        output<<nets[id]<<" v "<<dx(end)*pitch<<" "<<dy(end)*pitch<<" "<<dx(end)*pitch<<" "<<dy(end)*pitch<<" 0.5\n";
        p.hole=true;p.node=end;
    }
    for(auto &[id,ps]:pads){
        n=nets[id];
        if(n=="GND"){
            for(auto p:ps)if(!p.hole&&(!servo||p.ref!="U2.29"))todo.push_back({id,p,p,min(.55,p.size*.72),p.ref=="R213.2"||p.ref=="C1.2"||p.ref=="C325.2"||p.ref=="U5.3"||(servo&&p.ref=="C7.2")||(servo&&p.ref=="C9.2")||p.ref=="C303.2"||p.ref=="C307.2"||p.ref=="C308.2"||p.ref=="C301.2"||p.ref=="R237.2"||p.ref=="C310.2"||p.ref=="C324.2"?-500.:(p.size<.5?-80.:120.)});
            continue;
        }
        // Keep power branches off the four sense taps.
        for(auto [tap,shunt]:map<string,string>{{"R202.1","R200.1"},{"R203.1","R200.2"},{"R204.1","R201.2"},{"R205.1","R201.1"}}){
            auto a=find_if(ps.begin(),ps.end(),[&](auto p){return p.ref==tap;});
            if(a==ps.end())continue;
            auto s=find_if(ps.begin(),ps.end(),[&](auto p){return p.ref==shunt;});
            if(s==ps.end())return 2;
            todo.push_back({id,*a,*s,.23,-900});
            ps.erase(a);
        }
        double w=width(n);
        if(servo)w=regex_match(n,regex("DUMP|V[M]|U|V|W|SH_[UVW]"))?.65:(n=="VIN"||n=="LX"||n=="V33"?.33:.2);
        vector<Pad> tree{ps.front()};ps.erase(ps.begin());
        while(ps.size()){
            int d=INT_MAX,idx=-1;Pad from;
            for(auto &p:tree)for(int i=0;i<(int)ps.size();i++){
                int dis=length(p.node,ps[i].node);
                if(dis<d){d=dis;from=p;idx=i;}
            }
            Pad dest=ps[idx];tree.push_back(dest);ps.erase(ps.begin()+idx);
            if(from.size>dest.size)swap(from,dest);
            double width1=min(w,max(.16,from.size*.87));
            if(w>=1&&from.size>.58)width1=min(w,max(.85,from.size));
            if(regex_match(from.ref,regex("R31[02468]\\.1|R320\\.1"))||regex_match(dest.ref,regex("R31[02468]\\.1|R320\\.1")))width1=.22;
            double prio=d/(servo?25.:10.);
            if(from.size<.4&&!from.hole)prio-=120;
            if(w>=.6)prio-=85;
            if(n=="PV_IN"||n=="OV"||n=="GL_B")prio-=240;
            if(n=="PV_SNS"||n=="IN_SNS")prio-=450;
            if(n.size()==3&&(n[0]=='S'||n[0]=='P')&&n[2]=='G')prio-=350;
            if(from.ref.find("U20.")==0||dest.ref.find("U20.")==0)prio-=300;
            if(n=="SW_A"||n=="SW_B"||n=="SW_PS"||n=="LX")prio-=120;
            if(n=="PV_SNS"||n=="IN_SNS"||n=="BAT_SNS"||n=="OUT_SNS")prio-=70;
            if(n=="HOST_WD"||n=="HEART"||n=="RESET_N"||n=="GH_A"||n=="BUS3")prio-=290;
            if(n=="AXIS_4S"||n=="BANK"||n=="PV_SUM")prio-=190;
            todo.push_back({id,from,dest,width1,prio});
        }
    }
    ifstream preferences("boost.txt");
    double val;
    while(preferences>>n>>val)for(auto &t:todo)if(nets[t.id]==n)t.order-=val;
    stable_sort(todo.begin(),todo.end(),[](auto &a,auto &b){return a.order<b.order;});
    int miss=0;
    for(auto &t:todo){
        double w=t.width;bool done=false;
        if(servo)w=max(w,.2);
        for(double width:{w,.8,.55,.35,.23,servo?.20:.16}){
            if(width>w+1e-6)continue;
            if(route(t,width,0)){done=true;break;}
        }
        // Filled and capped via in a land only when an external escape failed.
        if(!done) done=route(t,servo?.2:.16,2);

        if(!done && nets[t.id]=="GND"){
            // A dense bypass cluster may share a neighbouring return.
            auto nearby=pads[t.id];
            stable_sort(nearby.begin(),nearby.end(),[&](Pad a,Pad b){return length(a.node,t.from.node)<length(b.node,t.from.node);});
            for(auto p:nearby){
                if(p.ref==t.from.ref||length(p.node,t.from.node)>400)continue;
                auto u=t;u.to=p;
                if(route(u,.22,3)||route(u,servo?.2:.16,3)){done=true;break;}
            }
        }
        if(!done && nets[t.id]!="GND"){
            auto &all=pads[t.id];
            // A fine signal branch may terminate on a different pad of the same
            // component when those pins form a common source or drain.
            for(auto &a:all){
                if(done)break;
                if(length(a.node,t.from.node)<55 && a.ref!=t.from.ref && a.ref.substr(0,a.ref.find('.'))==t.from.ref.substr(0,t.from.ref.find('.'))){
                    auto u=t;u.from=a;done=route(u,servo?.2:.16,1);
                }
            }
        }
        if(!done){cerr<<grid[t.from.node].get(t.id)<<" "<<grid[t.to.node].get(t.id)<<" "<<seen.size()<<" "<<nets[t.id]<<" "<<t.from.ref<<" "<<t.to.ref<<"\n";miss++;}
    }
    cerr<<"missing "<<miss<<" of "<<todo.size()<<", vias "<<vias<<"\n";
}
