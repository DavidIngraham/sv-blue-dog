// Fit courtyard rectangles in the 40 mm disc on a 0.05 mm grid.
// Fixed wire contacts, soft component targets and quarter turns of passives.
#include <bits/stdc++.h>
using namespace std;
struct Box {string r;double x,y,w,h,k,a,b;bool rot=false;};
vector<Box> boxes;
mt19937 rng(125);
double rnd(){return rng()/4294967296.;}
double score(int i,Box &p,double factor){
    double dx=p.x-p.a,dy=p.y-p.b;
    double radius=hypot(abs(p.x-20)+p.w,abs(p.y-20)+p.h);
    double overlap=pow(max(0.,radius-19.56),2)*3;
    for(int j=0;j<(int)boxes.size();j++){
        if(j==i)continue;
        auto &q=boxes[j];
        double a=p.w+q.w+.019-abs(p.x-q.x);
        if(a<=0)continue;
        double b=p.h+q.h+.019-abs(p.y-q.y);
        if(b>0)overlap+=min(a,b)*min(a,b)+.001;
    }
    return factor*overlap+(dx*dx+dy*dy)*p.k;
}
int main(){
    Box p;
    while(cin>>p.r>>p.x>>p.y>>p.w>>p.h>>p.k){
        p.a=p.x;p.b=p.y;p.x=round(p.x*20)/20;p.y=round(p.y*20)/20;
        p.k=p.r[0]=='U'?8:p.r[0]=='T'?.06:p.r[0]=='C'?1:.3;
#ifdef WIND_G
        static const set<string> local={"U1","U2","U3","U6","U7","U8","C10","C14","C16","C30","C32","C74"};
        if(local.count(p.r))p.k=90;
#endif
        boxes.push_back(p);
    }
    for(int step=0;step<6000000;step++){
        int i=rng()%boxes.size();
        Box &q=boxes[i];
        if(q.r[0]=='J')continue;
        p=q;
        double f=step/6000000.,scale=1+pow(10.,3.2-4*f);
        if(rnd()<.12&&p.r[0]!='U'&&p.r[0]!='T'&&p.k<90){swap(p.w,p.h);p.rot=!p.rot;}
        else{
            int lim=1+int(50*pow(1-f,3));
            p.x+=.05*(int(rng()%(2*lim+1))-lim);
            p.y+=.05*(int(rng()%(2*lim+1))-lim);
        }
        double factor=pow(10.,1.6+4*f);
        double delta=score(i,p,factor)-score(i,q,factor);
        if(delta<=0||rnd()<exp(-delta/(scale*.05+factor*.12*pow(1-f,2))))q=p;
    }
    int fail=0;
    for(int i=0;i<(int)boxes.size();i++){
        auto &b=boxes[i];
        cout<<b.r<<" "<<b.x<<" "<<b.y<<" "<<b.rot<<endl;
        if(score(i,b,1e9)>1e4){cerr<<b.r<<" ";fail++;}
    }
    cerr<<" unresolved "<<fail<<endl;
    return fail;
}
