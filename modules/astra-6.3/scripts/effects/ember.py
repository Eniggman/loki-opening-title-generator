"""Rebuild the engraved Production pass from a timed ink map."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import map_coordinates,maximum_filter
from scipy.interpolate import CubicSpline
import numpy as np
import subprocess
W,H=840,336
ox,oy=115,152
rng=np.random.default_rng(854)
with np.load(Path(__file__).resolve().parents[2]/'assets/layers/pen.npz',allow_pickle=False) as data:
 ink_mask,timeline=data['coverage'],data['arrival']
def frame(t):
 ink=ink_mask*np.clip((t-timeline)*105+.45,0,1)
 m=Image.fromarray(ink.astype('uint8')).resize((610,145),Image.Resampling.LANCZOS)
 mm=np.array(m,dtype='f')/255
 soft=np.array(m.filter(ImageFilter.GaussianBlur(.58)),dtype='f')/255
 mixed=(.37*mm+.63*soft)
 mixed=1-(1-mixed)**1.24
 return Image.fromarray(np.uint8(np.minimum(255,255*mixed)))
def warp(m):return np.asarray(Image.fromarray(m).transform((W,H),Image.Transform.AFFINE,(1,-.095,.095*(oy+86),0,1,0),Image.Resampling.BICUBIC),'f')/255
def masks():
 path=np.array([(261,46,.52),(277,56,.85),(305,53,1.4),(327,39,1.95),(343,23,2.4),(362,6,3.3),(390,-5,4.2),(414,-4,4.3),(426,5,3.1),(421,20,2.0),(399,31,1.35),(369,34,1.05),(343,26,1.05),(337,11,1.15),(348,-7,1.45),(374,-17,1.85),(411,-14,2.8),(443,0,4.1),(470,23,4.8),(486,42,3.8),(489,55,.95)])
 dist=np.r_[0,np.linalg.norm(np.diff(path[:,:2],axis=0),axis=1).cumsum()]
 curve=CubicSpline(dist/dist[-1],path,bc_type='natural')(np.linspace(0,1,2200))
 m=Image.new('L',(W*4,H*4))
 d=ImageDraw.Draw(m);p=0
 for n in range(401):
  if n>195:
   yield final
   continue
  b=np.zeros((H,W),np.uint8)
  t=2.815*min(1,n/157) if n<190 else 2.815+.095*min(1,(n-190)/5)
  b[oy:oy+145,ox:ox+610]=np.asarray(frame(t))
  if n>158:
   till=min(2200,round((n-158)*2200/33))
   for x,y,r in curve[p:till]:
    r*=.78
    d.ellipse(((x+ox-r)*4,(y+oy-r)*4,(x+ox+r)*4,(y+oy+r)*4),fill=255)
   p=till
   b=np.maximum(b,np.asarray(m.resize((W,H),Image.Resampling.LANCZOS)))
  final=warp(b)
  yield final
def cloudy(h,w,s):
 return np.asarray(Image.fromarray(rng.standard_normal((h//s+2,w//s+2)).astype('f')).resize((w,h),Image.Resampling.BICUBIC))
def blur(a,r):
 return np.asarray(Image.fromarray(np.uint8(np.clip(a*254,0,255))).filter(ImageFilter.GaussianBlur(r)),dtype='f')/254.
def fade(t):return np.clip(t,0,1)
def big(m):return np.asarray(Image.fromarray(m).resize((W,H),Image.Resampling.BICUBIC),np.float32)
def small(m):return .25*(m[1::2,1::2]+m[::2,::2]+m[::2,1::2]+m[1::2,::2])
h,w=H//2,W//2
yy,xx=np.indices((h,w),dtype='f')
Y,X=np.indices((H,W),dtype='f')
vapor=np.zeros((h,w),'f')
heat=vapor.copy()
# Turbulent stream functions with independent advection scales
fields=[]
for s in [31,14,7,4]:
 a=cloudy(2*h,w,s);b=cloudy(2*h,w,s)
 fields.append((np.array(np.gradient(a))*s,np.array(np.gradient(b))*s))
grain=cloudy(H,W,1)*.45+cloudy(H,W,3)*.60+cloudy(H,W,10)*.46+cloudy(H,W,19)*.4
fray=cloudy(H,W,2)
noise=cloudy(H,W,5)
# Flux of fresh and cooling strokes feeds the thermal plume.
def flow(src,hot,n):
 global vapor,heat
 vel=np.zeros((2,h,w),'f')
 for l,(a,b) in enumerate(fields):
  t=n*(.018+.009*l);row=min(int(.59*n),h)
  vel+=(a[:,row:row+h]*np.cos(t)+b[:,row:row+h]*np.sin(t))*[.56,.38,.25,.12][l]
 x0=xx-.14-.87*vel[0]-.25*np.sin(.053*yy+.1*n)
 y0=yy+1.02+.7*vel[1]+.85*np.minimum(heat,1.2)
 vapor=map_coordinates(vapor,[y0,x0],order=1,mode='constant')*.978
 heat=map_coordinates(heat,[y0,x0],order=1,mode='constant')*.932
 source=small(src+.115*hot)*np.maximum(.1,1+noise[::2,::2]*.63)
 heat+=source*1.15
 vapor+=source*.77
 # Wisps remain faint at the lower edge and break up as they cool.
 dens=big(vapor)
 gas=big(heat)
 v=fade(Y/85)*fade(X/64)*fade((W-X)/64)
 return (1-np.exp(-1.4*np.maximum(0,dens)))*v, fade(gas)
# Only the engraved strokes receive light. Keep the surrounding scene untouched.
micro=cloudy(H,W,1)
rock=.52*micro+.3*fray+.28*noise+.23*cloudy(H,W,13)+.17*cloudy(H,W,28)
def carve(m,hot,tip,tail,n,wisps,gas):
 # Occlusion from the upper left, the far bevel catches the key.
 a=fade(m*1.10)
 wide=maximum_filter(a,5)
 incise=fade(.74*wide+.26*blur(wide,.62))
 coverage=blur(m,11)
 v=blur(incise,1.22)
 top=np.roll(v,(2,1),(0,1))
 bottom=np.roll(v,(-2,-1),(0,1))
 lower=fade((top-bottom)*1.34)
 inner=blur(a,.55)
 shade=fade(np.roll(inner,(2,1),(0,1))*.67+np.roll(inner,(4,2),(0,1))*.33)
 bed=a*(.24+.76*shade)
 caustic=fade(1.0-np.roll(a,(-1,-1),(0,1)))*a
 illum=fade(.75+.16*grain+.10*micro+.053*np.sin(n*.13+X*.13))
 cool=fade(tail)
 temp=fade(hot*(1+.16*grain))
 core=fade(tip*1.55)
 c=np.zeros((H,W,3),np.float32)
 def add(s,r,g,b):
  c[:,:,0]+=s*r;c[:,:,1]+=s*g;c[:,:,2]+=s*b
 add(incise,11,2,2)
 add(lower*(1-a)*incise*(1+.23*rock),72,26,14)
 add(incise*(1-a)*lower**2*(.67+.35*rock),39,15,8)
 add(bed,65,2,3)
 add(bed*illum,108,9,5)
 add(caustic*(.65+.45*grain),57,12,1)
 add(a*cool,37,4,1)
 add(temp,112,36,4)
 add(core,107,134,40)
 add(blur(tip,4.5),320,84,19)
 add(blur(hot,11),194,20,1)
 add(wisps,120,107,102)
 add(wisps*(gas+coverage*1.2),162,17,1)
 return c

def simulate():
 prev=np.zeros_like(Y)
 hot=prev.copy();tail=prev.copy();tip=prev.copy()
 particles=[]
 for n,m in enumerate(masks()):
  diff=np.maximum(0,m-prev);prev=m
  hot=hot*.92+diff
  tail=tail*.981+diff
  tip=tip*.63+diff
  wisps,gas=flow(diff,hot,n)
  c=carve(m,hot,tip,tail,n,wisps,gas)
  # Pinpoint flecks detach only while a stroke is being burnt.
  if diff.sum()>7:
   y,x=np.where(diff>.26)
   if len(x):
    for _ in range(rng.poisson(1.1)):
     i=rng.integers(len(x));particles.append((x[i],y[i],rng.normal(.23,.86),rng.uniform(-2.3,-.6),rng.uniform(.55,1.3),rng.integers(7,26),n))
  particles=[p for p in particles if n-p[-1]<p[5]]
  for tx,ty,vx,vy,r,l,k in particles:
   t=n-k;x=tx+vx*t+.006*t*t;y=ty+vy*t+.019*t*t
   i=int(x);j=int(y)
   if 4<=i<W-5 and 4<=j<H-5:
    sy=slice(j-4,j+5);sx=slice(i-4,i+5)
    pix=((X[sy,sx]-x)**2+(Y[sy,sx]-y)**2)/(r*r)
    c[sy,sx]+=(np.exp(-pix)+.16*np.exp(-pix*.16))[:,:,None]*np.array([255,136,56])*((1-t/l)**1.4)
  yield np.uint8(np.clip(c,0,255))
if __name__=='__main__':
 if Path('ember.mp4').exists():raise SystemExit("Choose an empty working directory")
 cmd=['ffmpeg','-nostdin','-loglevel','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s','840x336','-framerate','60','-i','-','-vf','crop=840:326:0:0,format=yuv444p','-c:v','libx264','-preset','veryfast','-threads','3','-crf','10','-map_metadata','-1','ember.mp4']
 with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
  for rgb in simulate():proc.stdin.write(rgb[:,:,::-1].tobytes())
  proc.stdin.close()
  if proc.wait():raise SystemExit('Cannot encode signature')
