// D3Q19 BGK local W1G flow screen. Single precision lattice units.
// Binary stdin is a z,y,x solid mask. stdout contains final-window velocity
// samples, normalized by inlet speed. Fixed far field, halfway bounce back.
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
struct Vector { float x,y,z; };
using Cell=std::array<float,19>;
constexpr Vector e[]={{0,0,0},{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1},
 {1,1,0},{-1,-1,0},{1,-1,0},{-1,1,0},{1,0,1},{-1,0,-1},{1,0,-1},{-1,0,1},
 {0,1,1},{0,-1,-1},{0,1,-1},{0,-1,1}};
static inline Cell equilibrium(float rho, Vector v){
 Cell out;
 float v2=1-1.5f*(v.x*v.x+v.y*v.y+v.z*v.z);
 for(int q=0;q<19;q++){
   float u=3*(e[q].x*v.x+e[q].y*v.y+e[q].z*v.z);
   out[q]=rho*(q==0?1.f/3:q<=6?1.f/18:1.f/36)*(v2+u*(1+0.5f*u));
 }
 return out;
}
int main(int argc,char** argv){
 if(argc!=9)return 1;
#ifdef _WIN32
 _setmode(_fileno(stdin),_O_BINARY);
 _setmode(_fileno(stdout),_O_BINARY);
#endif
 int x=atoi(argv[1]),y=atoi(argv[2]),z=atoi(argv[3]),n=x*y*z,steps=atoi(argv[4]);
 float rate=1/atof(argv[5]);
 constexpr float speed=.065f;
 Vector u={speed*float(atof(argv[6])),speed*float(atof(argv[7])),speed*float(atof(argv[8]))};
 std::vector<unsigned char> mask(n);
 if(fread(mask.data(),1,n,stdin)!=size_t(n))return 2;
 std::vector<Cell> a(n,equilibrium(1,u)),b=a;
 std::vector<Vector> velocity(n);
 std::vector<int> fluid,wall;
 int off[19];
 for(int q=0;q<19;q++)off[q]=int(e[q].x+x*(e[q].y+y*e[q].z));
 for(int i=0;i<n;i++){
   if(mask[i])continue;
   velocity[i]={u.x/speed,u.y/speed,u.z/speed};
   if(i%x==0||i%x==x-1||i/x%y==0||i/x%y==y-1||i<x*y||i>=n-x*y)continue;
   bool near=false;
   for(int q=1;q<19;q++)near|=mask[i-off[q]]!=0;
   (near?wall:fluid).push_back(i);
 }
 for(int t=1;t<=steps;t++){
   bool save=t>steps-240 && (steps-t)%30==0;
   for(int near=0;near<2;near++)for(int i:near?wall:fluid){
     Cell f;
     float r=0,vx=0,vy=0,vz=0;
     for(int q=0;q<19;q++){
       float h=near&&mask[i-off[q]]?a[i][q%2?q+1:q-1]:a[i-off[q]][q];
       f[q]=h;r+=h;vx+=e[q].x*h;vy+=e[q].y*h;vz+=e[q].z*h;
     }
     Vector v={vx/r,vy/r,vz/r};
     auto eq=equilibrium(r,v);
     for(int q=0;q<19;q++)b[i][q]=f[q]+rate*(eq[q]-f[q]);
     if(save)velocity[i]={v.x/speed,v.y/speed,v.z/speed};
   }
   if(save&&fwrite(velocity.data(),sizeof(Vector),n,stdout)!=size_t(n))return 3;
   a.swap(b);
 }
}
