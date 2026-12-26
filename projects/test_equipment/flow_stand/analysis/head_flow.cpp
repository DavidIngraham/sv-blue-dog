// Staggered finite-volume flow around an inverted head. Lengths in mm,
// velocities divided by approach speed. Positive-face velocity storage.
// Binary input: three cell counts, three width vectors, byte solid mask
// in C order. Output: two consecutive means of cell-centred velocity.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace std;
using V=array<float,3>;
using Stencil=array<float,6>;
struct Cell{
    V inv,grad;
    Stencil coeff;
    float diag;
};

int main(int argc,char **argv){
    if(argc!=7)return 1;
    FILE *in=fopen(argv[1],"rb"),*out=fopen(argv[2],"wb");
    if(!in||!out)return 2;
    const float nu=0.015/atof(argv[3]),dt=atof(argv[4]);
    const int sweeps=atoi(argv[5]);
    const float blend=atof(argv[6]);
    int n[3];
    if(fread(n,4,3,in)!=3)return 3;
    vector<float> ds[3];
    for(int a=0;a<3;a++){
        if(n[a]<4||n[a]>500)return 3;
        ds[a].resize(n[a]+2);
        if(fread(&ds[a][1],4,n[a],in)!=size_t(n[a]))return 4;
        ds[a][0]=ds[a][1]; ds[a].back()=ds[a][n[a]];
    }
    const int s[]={ (n[1]+2)*(n[2]+2),n[2]+2,1 };
    const int size=(n[0]+2)*s[0];
    vector<unsigned char> solid(size),live(size);
    vector<Cell> mesh(size);
    vector<int> cells;
    vector<V> v(size),next(size),old(size),avg(size);
    vector<float> p(size),rhs(size),q(size);
    auto each=[&](auto op){
        for(int i=1;i<=n[0];++i)for(int j=1;j<=n[1];++j)for(int k=1;k<=n[2];++k)
            op(i*s[0]+j*s[1]+k,i,j,k);
    };
    each([&](int r,int i,int j,int k){
        int b=fgetc(in);
        if(b<0)exit(5);
        solid[r]=b;
        if(!b)cells.push_back(r);
        const int index[]={i,j,k};
        for(int a=0;a<3;a++){
            int l=index[a];
            mesh[r].inv[a]=1/ds[a][l];
            mesh[r].grad[a]=2/(ds[a][l]+ds[a][l+1]);
        }
    });
    fclose(in);
    each([&](int r,int i,int j,int k){
        if(solid[r])return;
        int index[]={i,j,k};
        auto &m=mesh[r];
        float den=0;
        for(int a=0;a<3;a++){
            const bool low=index[a]==1,high=index[a]==n[a];
            if(!solid[r+s[a]]&&(!high||a==0))live[r]|=1<<a;
            float l=(low||solid[r-s[a]])?0:m.inv[a]*mesh[r-s[a]].grad[a];
            float h=(live[r]&(1<<a))?m.inv[a]*m.grad[a]:0;
            m.coeff[2*a]=l; m.coeff[2*a+1]=h;
            den+=l+h;
        }
        m.diag=den>0?1/den:0;
        v[r][0]=live[r]&1;
        if(i==1)v[r-s[0]][0]=1;
    });
    next=v;
    // Slip duct walls, prescribed uniform inflow and zero pressure correction
    // in the downstream ghost layer. Interior solids are stationary no-slip.
    const int start=int(135/dt),window=int(65/dt);
    for(int t=0;t<start+2*window;t++){
        for(int r:cells){
            const Cell &m=mesh[r];
            for(int a=0;a<3;a++){
                if(!(live[r]&(1<<a)))continue;
                float val=v[r][a],rate=0;
                for(int b=0;b<3;b++){
                    int h=s[b],l=r-h,u=r+h;
                    float vel=a==b?val:.25f*(v[r][b]+v[l][b]+v[r+s[a]][b]+v[l+s[a]][b]);
                    float vl=v[l][a],vu=v[u][a];
                    float dl=m.inv[b],du=dl;
                    if(a!=b){
                        if(solid[l]||solid[l+s[a]])vl=-val;
                        else if(!mesh[l].inv[b])vl=b==0?0:val;
                        else dl=mesh[l].grad[b];
                        if(solid[u]||solid[u+s[a]])vu=-val;
                        else if(!mesh[u].inv[b])vu=val;
                        else du=m.grad[b];
                    }else if(!mesh[u].inv[b])vu=val;
                    else du=mesh[u].inv[b];
                    const float back=(val-vl)*dl,fwd=(vu-val)*du;
                    // Blend centred and upwind advection. Laplacian uses
                    // the difference of the two opposing face gradients.
                    const float adv=.5f*(1-blend)*(back+fwd)+blend*(vel>=0?back:fwd);
                    rate+=nu*(fwd-back)*(a==b?m.grad[b]:m.inv[b])-vel*adv;
                }
                const float forcing=t?1.5f*rate-.5f*old[r][a]:rate;
                next[r][a]=val+dt*(forcing-(p[r+s[a]]-p[r])*m.grad[a]);
                old[r][a]=rate;
            }
        }
        for(int r:cells){
            float div=0;
            for(int a=0;a<3;a++)div+=(next[r][a]-next[r-s[a]][a])*mesh[r].inv[a];
            rhs[r]=div/dt;q[r]=0;
        }
        for(int it=0;it<sweeps;it++){
            for(int r:cells){
                const Cell &m=mesh[r];
                float f=-rhs[r];
                for(int a=0;a<3;a++)f+=m.coeff[2*a]*q[r-s[a]]+m.coeff[2*a+1]*q[r+s[a]];
                q[r]+=1.45f*(f*m.diag-q[r]);
            }
        }
        for(int r:cells){
            p[r]+=q[r];
            for(int a=0;a<3;a++)if(live[r]&(1<<a))
                v[r][a]=next[r][a]-dt*(q[r+s[a]]-q[r])*mesh[r].grad[a];
        }
        if(t>=start)for(int r:cells)for(int a=0;a<3;a++)
            avg[r][a]+=(v[r][a]+v[r-s[a]][a])*(.5f/window);
        if(t==start+window-1||t==start+2*window-1){
            double rms=0,flux=0;float peak=0;
            each([&](int r,int i,int j,int k){
                if(!isfinite(avg[r][0]))exit(6);
                if(i==n[0])flux+=v[r][0]*ds[1][j]*ds[2][k];
                float div=0;
                for(int a=0;a<3;a++)div+=(v[r][a]-v[r-s[a]][a])*mesh[r].inv[a];
                rms+=div*div;peak=max(peak,abs(div));
                fwrite(&avg[r],sizeof(V),1,out);
                avg[r]={};
            });
            printf("%.8g %.8g %.8g\n",flux/20000,sqrt(rms/cells.size()),peak);
        }
    }
    fclose(out);
}
