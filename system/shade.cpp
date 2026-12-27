#include <math.h>
#include <algorithm>
#include <thread>
#include <vector>
using namespace std;
float sat(float a){return min(1.f,max(0.f,a));}
float smooth(float a){a=sat(a);return a*a*(3-2*a);}
template<typename F>void parallel(int h,F f){
 vector<thread> ts;
 for(int i=0;i<4;i++)ts.emplace_back([=]{for(int y=h*i/4;y<h*(i+1)/4;y++)f(y);});
 for(auto &t:ts)t.join();
}
// Height z in pixel units. Diffuse and rough specular are separate RGB terms.
extern "C" void shade(int w,int h,const float *z,const float *n,const float *dir,const float *light,float *out,float shadow,float gloss){
 constexpr int steps=14;
 struct Tap{int dx,dy;float fx,fy,inv;};
 Tap tap[20][steps];
 float bias=max(.055f,.48f*h/270.f);
 float hx[201],hy[201],hz[201],sinp[201];
 bool active[20]={};
 for(int j=0;j<201;j++){
  const float *l=dir+j*3;float k=1/sqrtf(2+2*l[2]);
  hx[j]=l[0]*k;hy[j]=l[1]*k;hz[j]=(1+l[2])*k;sinp[j]=sqrtf(max(0.f,1-l[2]*l[2]));
  if(j<200 && light[3*j]+light[3*j+1]+light[3*j+2]>0.00002)active[j/10]=true;
 }
 for(int a=0;a<20;a++)for(int k=0;k<steps;k++){
  float r=(.65f+2.15f*h/270.f)*powf((.39f*h)/(.65f+2.15f*h/270.f),k/float(steps-1));
  float x=r*dir[a*30+15],y=r*dir[a*30+16];
  tap[a][k]={int(floorf(x)),int(floorf(y)),x-floorf(x),y-floorf(y),1/r};
 }
 parallel(h,[&](int y){for(int x=0;x<w;x++){
  int i=x+y*w;float X=n[3*i],Y=n[3*i+1],Z=n[3*i+2];float *o=out+i*6;
  float u[3]={},v[3]={};
  for(int a=0;a<=20;a++){
   if(a<20&&!active[a])continue;
   float slope=-8;
   if(shadow>0 && a<20)for(auto &t:tap[a]){
    int xx=x+t.dx,yy=y+t.dy;
    if(xx<0||xx>=w-1||yy<0||yy>=h-1)break;
    const float *p=z+xx+w*yy;
    float top=p[0]+t.fx*(p[1]-p[0]),bot=p[w]+t.fx*(p[w+1]-p[w]);
    slope=max(slope,(top+t.fy*(bot-top)-z[i]-bias)*t.inv);
   }
   float cs=1/sqrtf(1+slope*slope),sn=slope*cs;
   for(int j=a*10;j<min(201,a*10+10);j++){
    const float*l=dir+j*3;
    float vis=(a==20||slope==-8)?1:1-shadow*smooth(.5f+3.45f*(sn*sinp[j]-cs*l[2]));
    float d=vis*max(0.f,X*l[0]+Y*l[1]+Z*l[2]);
    float b=max(0.f,X*hx[j]+Y*hy[j]+Z*hz[j]);
    b*=b;b*=b;b*=b;b*=b;
    float s=(b*(1-gloss)+gloss*b*b*b*b*2.5f)*d;
    for(int c=0;c<3;c++){u[c]+=light[j*3+c]*d;v[c]+=light[j*3+c]*s;}
   }
  }
  for(int c=0;c<3;c++){o[c]=u[c]+light[603+c];o[c+3]=v[c];}
 }});
}
// Full-resolution compositor. Preserve all spatial detail from target.
extern "C" void compose(int w,int h,const unsigned char *im,const float *field,const float *avg,float exposure,float spec,unsigned char *dst){
 float lut[256];unsigned char enc[65536];
 for(int i=0;i<256;i++)lut[i]=powf(i/255.f,2.04f);
 for(int i=0;i<65536;i++){
  float t=i/8192.f;
  if(t>.57f)t=1-.43f*.43f/(t-.14f);
  enc[i]=roundf(255*(t<.0031308f?12.92f*t:1.055f*powf(t,1/2.4f)-.055f));
 }
 parallel(h,[&](int y){for(int x=0;x<w;x++){
  int i=x+w*y;const float *p=field+i*8;
  float fg=smooth((p[6]-.12f)*3.f),local=p[7];
  float r=lut[im[3*i+2]],g=lut[im[3*i+1]],b=lut[im[3*i]];
  float val=(r+2*g+b)*.25f;
  float rough=1-.55f*sat((r-b)/(val+.08f));
  float tex=min(2.f,(val+.002f)/(local+.02f));
  for(int c=0;c<3;c++){
   float base=lut[im[3*i+2-c]]/(.82f+.53f*local);
   float diffuse=fg*(.90f*p[c]+.14f*avg[c])+(1-fg)*(.09f*p[c]+.42f*avg[c]);
   float shine=fg*rough*spec*(.14f+val)*tex*p[3+c];
   float t=base*(.044f+exposure*diffuse)+exposure*shine;
   dst[i*3+2-c]=enc[min(65535,max(0,int(t*8192+.5f)))];
  }
 }});
}
