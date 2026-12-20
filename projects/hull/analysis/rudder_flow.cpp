// Sectional low-Re D2Q9 BGK drag check. Positive lattice x is downstream,
// positive y is port. Read one uint8 mask in row-major order. Writes final
// four time-window means for momentum-exchange force per unit depth, lattice
// speed and density extrema. No turbulence, cavitation, hull or free surface.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

using Cell=std::array<float,9>;
constexpr int ex[]={0,1,-1,0,0,1,-1,1,-1};
constexpr int ey[]={0,0,0,1,-1,1,-1,-1,1};
constexpr int back[]={0,2,1,4,3,6,5,8,7};
constexpr float wt[]={4.f/9,1.f/9,1.f/9,1.f/9,1.f/9,1.f/36,1.f/36,1.f/36,1.f/36};

static inline void relax(Cell& out,const Cell& in,float rho,float u,float v,float omega) {
    float k=1.f-1.5f*(u*u+v*v);
    for(int q=0;q<9;++q){
        float dot=3.f*(ex[q]*u+ey[q]*v);
        out[q]=in[q]+omega*(wt[q]*rho*(k+dot*(1.f+0.5f*dot))-in[q]);
    }
}

int main(int argc,char** argv){
    if(argc!=6)return 1;
#ifdef _WIN32
    _setmode(_fileno(stdin),_O_BINARY);
#endif
    int nx=std::atoi(argv[1]),ny=std::atoi(argv[2]),steps=std::atoi(argv[3]);
    float u0=std::atof(argv[4]),tau=std::atof(argv[5]);
    if(nx<16||nx>2048||ny<16||ny>2048||steps<8||steps%8||!(tau>.5f&&tau<2.f&&u0>0.f&&u0<.1f))return 2;
    const int n=nx*ny;
    int delta[9];
    for(int q=0;q<9;++q)delta[q]=ex[q]+nx*ey[q];
    std::vector<unsigned char> solid(n);
    if(std::fread(solid.data(),1,n,stdin)!=size_t(n))return 3;
    Cell inlet{};
    relax(inlet,inlet,1.f,u0,0.f,1.f);
    std::vector<Cell> a(n,inlet),b=a;
    std::vector<int> fluid,wall;
    for(int y=1;y<ny-1;++y)for(int x=1;x<nx-1;++x){
        int i=x+y*nx;
        if(solid[i])continue;
        bool close=false;
        for(int q=1;q<9;++q)close|=solid[i-delta[q]]!=0;
        (close?wall:fluid).push_back(i);
    }
    double fx[4]={},fy[4]={};
    float low=1.f,high=1.f;
    const float omega=1.f/tau;
    for(int step=0;step<steps;++step){
        int window=(step-steps/2)/(steps/8);
        for(int near=0;near<2;++near)for(int i:near?wall:fluid){
            Cell f;
            for(int q=0;q<9;++q){
                if(near&&solid[i-delta[q]]){
                    f[q]=a[i][back[q]];
                    if(step>=steps/2){
                        fx[window]-=2.*f[q]*ex[q];
                        fy[window]-=2.*f[q]*ey[q];
                    }
                }else f[q]=a[i-delta[q]][q];
            }
            float rho=0;
            for(float x:f)rho+=x;
            const float u=(f[1]-f[2]+f[5]-f[6]+f[7]-f[8])/rho;
            const float v=(f[3]-f[4]+f[5]-f[6]-f[7]+f[8])/rho;
            if(!(rho>.75f&&rho<1.25f))return 4;
            low=std::min(low,rho);high=std::max(high,rho);
            relax(b[i],f,rho,u,v,omega);
        }
        // Uniform distant boundaries and extrapolated downstream population.
        for(int y=1;y<ny-1;++y)b[(y+1)*nx-1]=b[(y+1)*nx-2];
        a.swap(b);
    }
    for(int i=0;i<4;++i)std::printf("%.10g %.10g\n",fx[i]*8/steps,fy[i]*8/steps);
    std::printf("%.8g %.8g\n",low,high);
}
