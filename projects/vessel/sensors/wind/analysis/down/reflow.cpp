// Resume the Rev F router with unaffected net trees already in place.
// Input: Rev E router format. Seed and original input live beside the executable.
#define WIND_REFINE
#include "../layout/wind_route.cpp"
#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <sstream>
namespace fs=std::filesystem;
map<string,string> land;
set<int> changed;
map<int,set<int>> seed;
map<int,string> segments;
int main(int argc,char**argv){
    initialize();
    fs::path dir=fs::path(argv[0]).parent_path();
    int id,l;double a,b,c,d;string s,line;
    ifstream before(dir/"seed.in"), old(dir/"seed.out");
    if(!before||!old)return 2;
    while(getline(before,line)){
        istringstream row(line);row>>id>>l>>a>>b>>c>>d>>s;
        if(l<3)land[s]=line;
    }
    ofstream saved(dir/"trial.in");
    while(getline(cin,line)){
        saved<<line<<"\n";
        istringstream row(line);row>>id>>l>>a>>b>>c>>d>>s;
        if(l<3){
            obstacle(id,l,a,b,c,d,true);
            if(land.at(s)!=line)changed.insert(id);
        }else{
            if(jobs[id].empty())order.push_back(id);
            jobs[id].push_back({grid(a)+W*grid(b),grid(c)+W*grid(d),l==4,s,{}});
        }
    }
    saved.close();
    while(getline(old,line)){
        istringstream row(line);row>>id>>l>>a>>b>>c>>d;
        int u=grid(a)+W*grid(b),v=grid(c)+W*grid(d);
        segments[id]+=line+"\n";
        if(l==2){
            seed[id].insert(u+2*N);
            if(!clear_of(drill[u],id))changed.insert(id);
        }else{
            int dx=x(v)-x(u),dy=y(v)-y(u);
            int step=(dx>0)-(dx<0)+W*((dy>0)-(dy<0));
            for(int i=u;;i+=step){
                seed[id].insert(i+l*N);
                if(!clear_of(copper[i+l*N],id))changed.insert(id);
                if(i==v)break;
            }
        }
    }
    for(int k:order)if(!changed.count(k))
        for(int n:seed[k])occupy(n,1,occ);
    cerr<<changed.size()<<" initial trees\n";
    for(int pass=0;pass<1200;pass++){
        round_no=pass+38;
        penalty=min(1800,120+pass*18);
        if(pass%20==19)reverse(order.begin(),order.end());
        int conflicts=0;
        for(int k:order){
            auto &group=jobs[k];
            bool fresh=!changed.count(k);
            bool dirty=!fresh&&!pass;
            auto cost_site=[&](int n){
                if(!occ[n])return;
                dirty=true;conflicts++;
                hist[n]+=n>=2*N?710:125;
                for(int i=-2;i<=2;i++)for(int j=-2;j<=2;j++)hist[n+i+j*W]+=n>=2*N?55:10;
            };
            if(fresh){
                for(int n:seed[k])occupy(n,-1,occ);
                for(int n:seed[k])cost_site(n);
            }else{
                for(auto &j:group)for(int n:j.path)occupy(n,-1,occ);
                for(auto &j:group)for(int n:j.path)cost_site(n);
            }
            if(dirty){
                changed.insert(k);
                for(auto &j:group){
                    route(k,j);
                    if(!j.plane)for(int n:j.path)if(n<2*N)branch[n]=1;
                }
                for(auto &j:group)for(int n:j.path)if(n<2*N)branch[n]=0;
                for(auto &j:group)for(int n:j.path)if(n>=2*N){
                    plated[n%N]=0;occupy(n,-1,local);
                }
            }
            if(changed.count(k)){
                for(auto &j:group)for(int n:j.path)occupy(n,1,occ);
            }else for(int n:seed[k])occupy(n,1,occ);
        }
        cerr<<pass<<" overlaps "<<conflicts<<endl;
        if(pass&&!conflicts){
            for(int k:order){
                if(changed.count(k)){for(auto &j:jobs[k])output(j,k);}
                else cout<<segments[k];
            }
            return 0;
        }
    }
    return 1;
}
