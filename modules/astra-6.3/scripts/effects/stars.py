import numpy as np
from PIL import Image
from scipy import ndimage as nd
W,H=1920,780
rng=np.random.default_rng(419378)
def smooth(t):
 t=np.clip(t,0,1)
 return t*t*(3-2*t)
stars=np.zeros((H,W,3),dtype='f')
def sprinkle(x,y,r,v,hue,flare=0,axis=0):
 if not(24<x<W-24 and 24<y<H-24):return
 c,s=np.cos(axis),np.sin(axis)
 sl=np.s_[int(y)-22:int(y)+23,int(x)-22:int(x)+23]
 Y,X=np.mgrid[int(y)-22:int(y)+23,int(x)-22:int(x)+23]
 a=(X-x)*c+(Y-y)*s
 b=(Y-y)*c-(X-x)*s
 q=(a*a+b*b)/r**2
 z=np.exp(-.5*q)+.123*np.exp(-.059*q)
 if flare:
  z+=flare*(np.exp(-np.abs(a)*.195-b*b*1.6)+.67*np.exp(-np.abs(b)*.24-a*a*1.73)+.132*np.exp(-.011*q))
 stars[sl]+=z[:,:,None]*hue*v
pal=np.array([[.89,.94,1.06],[.84,.95,1.13],[1.,.97,.93],[1.1,.94,.78],[.94,.95,1.03]])
def place(x,y):
 # Clear space for both lines for the duration of the animation.
 band=smooth((y-150)/118)*smooth((622-y)/110)*smooth((903-abs(x-960))/140)
 zone=smooth((y-507)/63)*smooth((487-abs(x-960))/140)
 return (1-.97*band)*(1-zone)*smooth(min(x,W-x,y,H-y)/85)
for i in range(710):
 x=rng.uniform(0,W);y=rng.uniform(0,H)
 s=rng.random()
 r=rng.uniform(.53,.90)+s**6*.49
 v=(15+47*s**3.7)*rng.uniform(.70,1.2)
 sprinkle(x,y,r,v*place(x,y),pal[rng.integers(0,len(pal))])
for x,y in [(178,180),(515,633),(1578,164),(1077,106),(1718,580),(405,102),(1802,263)]:
 for i in range(rng.integers(14,31)):
  xx,yy=rng.normal(x,59),rng.normal(y,24)
  sprinkle(xx,yy,rng.uniform(.55,1.05),place(xx,yy)*rng.uniform(9,37),pal[rng.integers(0,5)])
for x,y,r,v,fl,axis in [(163,197,1.22,61,.32,.09),(506,650,1.37,68,.27,-.11),(814,128,1.03,59,.13,0),(1192,171,1.2,42,.22,-.13),(1571,121,1.26,66,.36,.05),(1752,572,1.11,56,.18,.17),(1445,683,1.2,48,.08,.1),(242,523,1.34,49,.14,-.04)]:
 sprinkle(x+.32,y+.28,r,v*place(x,y),pal[rng.integers(0,5)],fl,axis)
stars=np.uint8(np.clip(stars,0,134))
from pathlib import Path
if Path('stars.png').exists(): raise SystemExit("Choose an empty working directory")
Image.fromarray(stars).save("stars.png")
