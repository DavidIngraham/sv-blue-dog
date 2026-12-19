// D2Q9 lattice Boltzmann section through a repeating row of straightener slots.
// stdin rows: cells per 16 mm pitch, depth mm, axial and lateral m/s,
// axial lattice velocity, domain transits. Output two successive mean profiles.
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <vector>

using F = std::array<double,9>;
// Rest, E,N,W,S, NE,NW,SW,SE
constexpr int cx[]={0,1,0,-1,0,1,-1,-1,1};
constexpr int cy[]={0,0,1,0,-1,1,1,-1,-1};
constexpr int rev[]={0,3,4,1,2,7,8,5,6};
constexpr double w[]={4./9,1./9,1./9,1./9,1./9,1./36,1./36,1./36,1./36};

inline void collide(F& f,double omega){
    double rho=0;
    for(double v:f) rho+=v;
    const double x=(f[1]-f[3]+f[5]-f[6]-f[7]+f[8])/rho;
    const double y=(f[2]-f[4]+f[5]+f[6]-f[7]-f[8])/rho;
    const double b=1-1.5*(x*x+y*y);
    // Project non-equilibrium populations onto the stress tensor before relaxation.
    const double xx=f[1]+f[3]+f[5]+f[6]+f[7]+f[8]-rho*(1./3+x*x);
    const double yy=f[2]+f[4]+f[5]+f[6]+f[7]+f[8]-rho*(1./3+y*y);
    const double xy=f[5]-f[6]+f[7]-f[8]-rho*x*y;
    for(int k=0;k<9;k++){
        const double p=3*(cx[k]*x+cy[k]*y);
        const double stress=(cx[k]*cx[k]-1./3)*xx+(cy[k]*cy[k]-1./3)*yy+2*cx[k]*cy[k]*xy;
        f[k]=w[k]*(rho*(b+p+0.5*p*p)+4.5*(1-omega)*stress);
    }
}

struct Case {int n,depth; double speed,draft,u,transits;};

std::string solve(Case c){
    const auto [n,depth,speed,draft,u,transits]=c;
    const double h=16./n, v=u*draft/speed;
    const double omega=1/(0.5+3*1.5e-5*u/(speed*h*0.001));
    const int nx=16*n, station=std::lround((16+206)/h);
    const int steps=std::lround(transits*nx/u),window=std::lround(.35*nx/u);
    const int wall=std::lround(.55/h);
    std::vector<F> a(nx*n),b(nx*n);
    std::vector<std::array<int,9>> src(nx*n);
    const int end=n+std::lround(depth/h);
    auto solid=[=](int i,int j){return i>=n && i<end && j<wall;};
    for(int i=0;i<nx;i++)for(int j=0;j<n;j++){
        const int q=i*n+j;
        for(int k=0;k<9;k++){
            const int r=i-cx[k], s=(j+n-cy[k])%n;
            src[q][k]=solid(r,s)?-1:(r<0||r>=nx?q:r*n+s);
            a[q][k]=w[k]*(1+3*cx[k]*u);
        }
        collide(a[q],1);
    }
    std::vector<double> sum(4*n);
    double square=0;
    for(int t=0;t<steps;t++){
        for(int i=0;i<nx;i++)for(int j=0;j<n;j++){
            if(solid(i,j))continue;
            const int q=i*n+j;
            F f;
            for(int k=0;k<9;k++){
                const int p=src[q][k];
                f[k]=p<0?a[q][rev[k]]:a[p][k];
            }
            if(i==0){ // prescribed velocity, reconstruct incoming populations
                const double rho=(f[0]+f[2]+f[4]+2*(f[3]+f[6]+f[7]))/(1-u);
                f[1]=f[3]+2*rho*u/3;
                const double d=(rho*v-f[2]+f[4])/2;
                f[5]=f[7]+rho*u/6+d;
                f[8]=f[6]+rho*u/6-d;
            }else if(i==nx-1){ // zero streamwise gradient
                f=a[q-n];
            }
            if(i==station && t>=steps-2*window){
                double rho=0;
                for(double val:f)rho+=val;
                double x=(f[1]-f[3]+f[5]-f[6]-f[7]+f[8])/rho/u;
                double y=(f[2]-f[4]+f[5]+f[6]-f[7]-f[8])/rho/u;
                const bool last=t>=steps-window;
                const int offset=last?2*n:0;
                sum[offset+j]+=x/window;
                sum[offset+n+j]+=y/window;
                if(last)square+=(x*x+y*y)/window/n;
            }
            if(i!=nx-1)collide(f,omega);
            b[q]=f;
        }
        a.swap(b);
    }
    std::ostringstream row;
    row<<std::setprecision(11)<<n<<" "<<depth<<" "<<speed<<" "<<draft<<" "<<u<<" "<<transits<<" "<<square;
    for(double x:sum)row<<" "<<x;
    return row.str();
}

int main(){
    Case c;
    std::vector<Case> jobs;
    while(std::cin>>c.n>>c.depth>>c.speed>>c.draft>>c.u>>c.transits){
        if(c.n<16||c.n>128||c.depth<0||c.depth>100||c.speed<=0||c.u<=0||c.u>.1||c.transits<1)return 1;
        jobs.push_back(c);
    }
    if(jobs.empty()||!std::cin.eof())return 1;
    #pragma omp parallel for schedule(dynamic) num_threads(8)
    for(int i=0;i<int(jobs.size());i++){
        auto row=solve(jobs[i]);
        #pragma omp critical
        std::cout<<row<<std::endl;
    }
}
