#include <cstdio>
#include <cmath>
#include <algorithm>
#include <random>
#include <vector>
#include <cstring>
using namespace std;
constexpr int W=1920,H=780,S=W*1012,L=W*H;
unsigned char film[S*3/2];
float fx[L], matte[L/4], endmask[L/4], lut[8193];
float t, intensity; constexpr bool gold=true;
mt19937 rng(43210);
float rnd(){return float(rng())/4294967296.f;}
float sat(float x){return min(1.f,max(0.f,x));}
float smooth(float x){x=sat(x);return x*x*(3-2*x);}
float sq(float x){return x*x;}
float gauss(float d){return lut[min(8192,int(d*760))];}
void point(float x,float y,float s,float amp){
 int r=ceilf(2.95*s);
 int x0=max(0,int(x)-r),x1=min(W-1,int(x)+r),y0=max(0,int(y)-r),y1=min(H-1,int(y)+r);
 float q=.5f/(s*s);
 for(int j=y0;j<=y1;j++){
  float d=sq(j-y)*q;
  for(int i=x0;i<=x1;i++) fx[j*W+i]+=amp*gauss(d+sq(i-x)*q);
 }
}
void star(float x,float y,float s,float amp,bool flare){
 point(x,y,s,amp);
 if(s>.81f)point(x,y,3*s,.128f*amp);
 if(!flare)return;
 point(x,y,8*s,.052f*amp);
 for(int k=1;k<22*s;k++){
  float w=amp*.36*expf(-k/(5*s));
  for(int dir:{-1,1}){
   point(x+dir*k,y+dir*k*.07f,.57f,w);
   point(x-dir*k*.07f,y+dir*k,.55f,w*.66f);
  }
 }
}
struct Spark{float x,y,d,s,b,p,v;bool flare;};
vector<Spark> stars;
void init(){
 for(int i=0;i<=8192;i++)lut[i]=expf(-i/760.f);
 for(int j=0;j<H/2;j++)for(int i=0;i<W/2;i++){
  float x=i*2+1,y=j*2+1;int u=j*W/2+i;
  float band=smooth((y-145)/158)*smooth((642-y)/161)*smooth(min(x,1920-x)/221);
  matte[u]=1-.88*band;
  endmask[u]=1-smooth((y-502)/83)*smooth((517-abs(x-960))/160);
 }
 for(int i=0;i<(gold?390:2350);i++){
   float x=2050*rnd()-65,y=880*rnd()-50,d=rnd(),p=rnd();
   float size=.39+.3*d+.42*powf(p,10);
   float b=(15+90*powf(p,5))*(.65+.68*d);
   stars.push_back({x,y,d,size,b,rnd()*6.28f,.48f+rnd()*1.64f,i<10&&!gold});
 }
}
void space(){
 for(auto &a:stars){
  float z=t-9;
  float f=1+(.0015+.009*a.d*a.d)*z;
  float x=(a.x-960)*f+960+sin(t*.28)*6*a.d;
  float y=(a.y-390)*f+390+z*.3;
  float b=a.b*(.8+.22*sin(t*a.v+a.p)+.09*sin(t*a.v*1.91+a.p))*(.90+.48*powf(max(0.f,sinf(t*.93f+a.p)),16));
  if(gold){x=a.x+z*a.d*4;y=a.y-z*(1+a.d*6)+12*sin(a.p+t*.5);b*=.82;}
  star(x,y,a.s,b,a.flare);
 }
}
// Cubic arcs share control points at time forks. The strands undulate in a
// coherent field, while hot knots carry separate waves down each fork.
struct Path{float x0,y0,x1,y1,x2,y2,x3,y3, weight,offset,spread;};
Path paths[]={
 {-70,49, 100,25, 168,180, 347,173, 1,0,24},
 {347,173, 680,145, 692,-43, 1050,-55, .86,380,17},
 {347,173, 640,152, 794,248, 1098,132, .62,380,14},
 {1098,132, 1410,11, 1515,144, 1715,102, .95,1160,22},
 {1715,102, 1840,76, 1853,10, 1990,-12, .88,1790,17},
 {1715,102, 1831,83, 1906,202, 2010,206, .53,1790,13},
 {1098,132, 1267,71, 1349,3, 1389,-69, .45,1160,9},
 {347,173, 522,161, 575,283, 701,350, .34,380,9},
 {-40,337, 126,294, 91,194, 347,173, .35,60,17},
 {-25,665, 167,707, 209,565, 437,588, .91,1080,25},
 {437,588, 665,609, 674,814, 1020,841, .65,1560,20},
 {437,588, 797,609, 958,529, 1385,619, .42,1560,19},
 {1385,619, 1594,670, 1706,464, 1982,448, .81,2510,19},
 {1385,619, 1548,657, 1657,793, 1990,653, .93,2510,29},
 {1385,619, 1558,649, 1496,886, 1733,916, .42,2510,10},
 {-28,788, 183,779, 230,580, 437,588, .47,1100,13},
 {1098,132, 1460,3, 1575,296, 1976,375, .32,1160,16}
};
float bez(float a,float b,float c,float d,float u){
 float r=1-u;return a*r*r*r+3*b*r*r*u+3*c*r*u*u+d*u*u*u;
}
void lines(){
 int k=0;
 for(auto a:paths){
  k++;
  float len=hypotf(a.x3-a.x0,a.y3-a.y0)*1.08;
  switch(k){case 1:len=380;break;case 3:len=780;break;case 4:len=630;break;case 9:len=320;break;case 10:len=480;break;case 12:len=950;break;case 16:len=460;break;}
  int samples=int(len*1.25);
  float speed=126*t+32*sin(t*.74);
  float lead=615*t-80;
  for(int i=0;i<samples;i++){
   float u=i/(float)samples;
   float x=bez(a.x0,a.x1,a.x2,a.x3,u),y=bez(a.y0,a.y1,a.y2,a.y3,u);
   float v=a.offset+u*len;
   float progress=smooth((lead-v+260)/300);
   if(!progress)continue;
   float drift=9*sin(.009*x+.011*y+.47*t)+5*sin(.016*x-.021*y-.73*t)+2.1*sin(.044*x-.96*t+.008*y);
   y+=drift;
   float p=remainderf(v-speed,787);
   float knot=gauss(sq(p/57))+gauss(sq(p/9))*.65;
   float chaos=.72+.16*sin(.18*v+.95*t)+.12*sin(.31*v-1.6*t);
   float env=progress*(.61+.3*sin(v*.013-t*.83)+.15*sin(v*.037-t*1.4)+1.17*knot);
   float w=a.weight*(.25+.75*env)*progress;
   float rad=a.spread*powf(max(0.f,sinf(3.14159265f*u)),.7f)*(.7+.28*sin(.018*v+t*.57));
   for(int strand=0;strand<8;strand++){
    float b=strand+1;
    float d=rad*(.13*b)*(.76*sin(.012*v+.62*t+b*6.9+k)+.56*sin(.023*v-.88*t+b*4.6)+.21*sin(.047*v+.39*t+1.55*b));
    float gain=(strand==0?43.f:15.f)*w*chaos*(.68+.32*sin(v*.023+b*9+.89*t));
    point(x,y+d,.57+strand*.03,gain);
   }
   if(i%3==0)point(x,y,4.4f,w*5.8);
   if(i%10==0)point(x,y,14.5f,w*1.6);
   if(i%25==0)point(x,y,35.f,w*.41);
   if(abs(p)<len/samples)star(x,y,1.4,progress*a.weight*154*(1-abs(p)*samples/len)*(.38+.62*smooth(min(u,1-u)*17)),true);
  }
  for(int j=0;j<int(len/2);j++){
   float v=fmodf(rnd()*len+t*(3+18*rnd()),len);
   float u=v/len;
   float x=bez(a.x0,a.x1,a.x2,a.x3,u),y=bez(a.y0,a.y1,a.y2,a.y3,u);
   float d=(rnd()-.5f)*rnd()*111;
   y+=9*sin(.009*x+.011*y+.47*t)+5*sin(.016*x-.021*y-.73*t+.0001)+d+3*sin(t+j);
   float b=rnd();
   point(x,y,.45+.46*b,smooth((lead-v-a.offset+260)/300)*a.weight*(15+94*powf(b,6))*(.64+.36*sin(j*4+t*1.77)));
  }
 }
}

inline void blend(){
 float end=smooth((t-13.8)/1.45);
 float cb=gold?-.43f:.253f,cr=gold?.373f:-.084f;
 for(int j=0;j<H;j+=2){
  int idx=(j+116)*W;
  int uv=idx/4;
  for(int i=0;i<W;i+=2){
   int k=(j*W+i*2)/4;
   float mask=matte[k]*(1-end*(1-endmask[k]))*intensity;
   int pix=idx+i, c=uv+i/2; float sum=0;
   for(int off:{0,1,W,W+1}){
    int u=pix+off;
    float raw=fx[u-116*W]*mask;
    float lum=sat((93-film[u])*(1.f/58));
    float v=min(206.f,raw*lum);
    film[u]=min(235,int(film[u]+v+.5f));
    sum+=min(82.f,v);
   }
   film[S+c]=clamp(int(film[S+c]+sum*(cb*.25f)+.5f),16,240);
   film[S+S/4+c]=clamp(int(film[S+S/4+c]+sum*(cr*.25f)+.5f),16,240);
  }
 }
}
int main(){
 init();
 for(int n=0;n<1195;n++){
   memset(film,16,S);memset(film+S,128,S/2);
   t=n/60.f;
   intensity=smooth((t-.1)/1.94)*smooth((1195-t*60)/26);
   if(intensity>0){
     memset(fx,0,sizeof fx);space();rng.seed(2398);lines();blend();
   }
   if(fwrite(film,1,sizeof film,stdout)!=sizeof film)return 1;
 }
}
