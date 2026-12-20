"""Raster type, exposure chart and local optical effects. Coordinates use 60 Hz."""
import json, math, unicodedata
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SEQ = json.loads((ASSETS/"sequence.json").read_text(encoding="utf-8"))
FACES = json.loads((ASSETS/"type/index.json").read_text(encoding="utf-8"))
with np.load(ASSETS/"motion.npz", allow_pickle=False) as z:
    TRACK, MOVE, FADE = (z[k] for k in ("track", "move", "fade"))
LOOKALIKE = dict(zip("АВЕКМНОРСТУХІ", "ABEKMHOPCTYXI"))
CYR = [3,6,8,9,14,19,21,23]
ORDER = [18,19,12,15,22,21,19]
RESAMPLE = Image.Resampling.LANCZOS

def normalize(text):
    word = " ".join(unicodedata.normalize("NFC", text).upper().replace("’","'").split())
    bad = set(word)-set(" "+''.join(x[0] for x in FACES))
    if bad: raise ValueError("Unsupported characters: "+''.join(sorted(bad)))
    if not 1<=len(word)<=18 or not any(c.isalnum() for c in word):
        raise ValueError("Use 1–18 positions including spaces and at least one letter or digit")
    return word

def ease(u):
    u = max(0., min(1., u))
    return u*u*(3.-2.*u)

@lru_cache(24)
def atlas(index):
    with Image.open(ASSETS/"type"/("%02d.png"%index)) as im:
        return im.copy()

@lru_cache(500)
def glyph(c, style):
    c = LOOKALIKE.get(c,c)
    idx = style if style<24 else {24:9,25:5,26:22,27:19,28:14,29:21,30:19,31:15}[style]
    if c not in FACES[idx][0]:
        available = [i for i in CYR if c in FACES[i][0]] or [i for i,f in enumerate(FACES) if c in f[0]]
        idx = available[(style*5+1)%len(available)]
    n = FACES[idx][0].index(c)
    x,y = 256*(n%10),288*(n//10)
    a = atlas(idx).crop((x,y,x+256,y+288))
    a = a.crop(a.getbbox())
    if style in (26,28):
        w,h=a.size
        a=a.transform((w+round(.20*h),h),Image.Transform.AFFINE,(1,.20,-.20*h,0,1,0),Image.Resampling.BICUBIC)
    if style==24:
        a=a.resize((18,19)).point(lambda b: 255 if b>91 else 0).resize((220,252),Image.Resampling.NEAREST)
    if style in (5,6,8,19,20,21,27,30): a=a.filter(ImageFilter.MaxFilter(5))
    return a

def blurred(a,r):
    return np.asarray(a.filter(ImageFilter.GaussianBlur(r)),dtype='f')/255

def expose(mask, worn, rng):
    # Air around each silhouette is part of the glyph, not a panel under the word.
    w,h=mask.size
    pad=max(30,int(min(h*.68,114)))
    p=Image.new("L",(w+2*pad,h+2*pad))
    p.paste(mask,(pad,pad))
    s=max(.34,min(1,h/170))
    core=.82*blurred(p,1.94*s)+.18*blurred(p,4*s)
    halo=sum(a*blurred(p,r*s) for r,a in ((6,.16),(15,.23),(30,.42),(53,.40)))
    v=core+(1-core)*np.minimum(halo*1.14,.72)
    noise=rng.normal(size=v.shape).astype('f')
    if worn:
        scuffs=np.asarray(Image.fromarray(noise[::5,::5]).resize(p.size,Image.Resampling.BICUBIC))
        v*=1-np.clip(.085*(noise+.78*scuffs+.18),0,.38)
    v*=1.+noise*.027
    return Image.fromarray(np.clip(v*183,0,192).astype('uint8'))

def layout(title,k,scale):
    # Sample seven independent style lanes at the new word's actual length.
    rng=np.random.default_rng(900+k)
    count=len(title)
    width=sum(.56 if c==" " else 1 for c in title)
    factor=.793+.223*(SEQ["edges"][k+1]/1114.)
    step=min(266,1640/width)*factor
    amp=min(1.13,(7/width)**.58)
    cursor=960-width*step/2
    pieces=[]
    for i,c in enumerate(title):
        if c==" ":
            cursor+=.56*step
            continue
        x=cursor+step/2
        cursor+=step
        lane=round(i*6/max(1,count-1)) if count>1 else 3
        lock=(34,36,38,40,36,38,38)[lane]
        locked=k>=lock
        style=SEQ['chart'][k][lane]
        if count>7 and i%2 and not locked: style=(style+7+i)%24
        if locked: style=[26,27,12,31,28,29,30][lane] if count<=7 else ORDER[i%7]
        if locked and style==12 and c not in "IІ1": style=21
        a=glyph(c,style)
        if locked:
            dy=[9,-4,8,7,16,-4,10][lane]
            h=[184,154,166,237,174,158,155][lane]*factor*amp
            dx=0
        else:
            h=(rng.uniform(117,242) if lane in (1,5,6) else SEQ["heights"][k][lane])*amp
            dx=rng.uniform(-.062,.062)*step
            dy=rng.uniform(-13,13)
        aspect=a.width/a.height
        w=min(step*(.82 if locked else .84),h*min(1.20,aspect**.76))
        if c in "-.':": w=step*.43; h=w/aspect; dy=56 if c=="." else (-65 if c=="'" else 0)
        if c in "IІ1'": w=min(w,step*.42)
        h=min(h,267)
        # Very wide glyphs keep counters open even in long titles.
        w=max(min(step*.23,32),w)
        mask=a.resize((max(2,round(w)),max(2,round(h))),RESAMPLE)
        worn=style==26 or (not locked and k in (12,15,16,17,19,25,26,34,35,37))
        tile=expose(mask,worn,rng)
        if scale!=1: tile=tile.resize(tuple(round(d*scale) for d in tile.size),RESAMPLE)
        pieces.append((tile,(x+dx)*scale,(390+dy)*scale,lane))
    return pieces

def paste(tiles,size,motion=None):
    q=Image.new("L",size)
    for a,x,y,lane in tiles:
        if motion is not None:
            x+=motion[lane,0]
            y+=motion[lane,1]
        u,v=round(float(x)-a.width/2),round(float(y)-a.height/2)
        box=(u,v,u+a.width,v+a.height)
        q.paste(ImageChops.lighter(q.crop(box),a),(u,v))
    return q

def shine(a,k,scale,prism):
    # Relocate the optical axis to a real edge of the new lettering.
    w,h=a.size
    small=a.resize((480,195))
    y,x=np.where(np.asarray(small)>103)
    target=240+(SEQ['focus'][k]-3)*49
    cost=(x-target)**2*.007 + ((y if k%2 else 195-y)*.82)
    j=cost.argmin()
    cx,cy=round((x[j]+.5)*w/480),round((y[j]+.5)*h/195)
    axis=Image.new('L',a.size)
    if prism:
        d=ImageDraw.Draw(axis)
        for dx in range(-int(165*scale),int(165*scale)+1):
            d.line((cx+dx,cy-1,cx+dx,cy+1),fill=int(58*math.exp(-(dx/(81*scale))**2)))
        axis=axis.filter(ImageFilter.GaussianBlur(1.3*scale))
        r=17*scale
        glow=Image.new('L',a.size)
        ImageDraw.Draw(glow).ellipse((cx-r,cy-r,cx+r,cy+r),fill=66)
        axis=ImageChops.add(axis,glow.filter(ImageFilter.GaussianBlur(r)))
    halo=small.filter(ImageFilter.GaussianBlur(6)).resize((w,h))
    return ImageChops.add(axis,halo.point(lambda b:b*(.22 if prism else .103)))

def shade(im,level,tint=0):
    lut=[]
    for factor in (.962-tint,1.0,.963+tint):
        lut.extend([min(255,round(b*level*factor)) for b in range(256)])
    return im.point(lut,"RGB")

def light_102(value):
    # Apply the tone curve only to the title, before the gold and ember layers.
    y=value*219/255
    raised=y*(1+.18*ease((y-15)/73))
    if raised>197:
        raised=197+21*(1-math.exp(-(raised-197)/21))
    return round(raised*255/219)

LIGHT_102=[light_102(i) for i in range(256)]

def moving(title,mode,scale):
    size=(int(1920*scale),int(780*scale))
    last=None
    for n in range(1403):
        if n<6 or n>=(1320 if mode=='9.1' else 1195):
            yield None
            continue
        pos,gain,dx,dy,zoom=TRACK[n]
        k=40 if n>=912 else (0 if pos==51 else int(pos))
        if k!=last:
            tiles=layout(title,k,scale)
            base=paste(tiles,size)
            optic=shine(base,k,scale,mode=='9.2') if mode!='10.2' else None
            last=k
        if n>=912:
            layer=paste(tiles,size,MOVE[n-912]*1.38*scale)
        else:
            # Preserve the slight push-in of each exposure.
            z=float(zoom)
            layer=base.transform(size,Image.Transform.AFFINE,
                (1-z,0,z*size[0]*.5-float(dx)*scale,0,1-z,z*size[1]*.5-float(dy)*scale),Image.Resampling.BILINEAR)
        tint=0.
        if mode!='10.2' and 113<=n<919:
            age=n-SEQ['edges'][k+1]
            pulse=math.exp(-(age/6.25)**2)*ease((n-109)/32)*ease((919-n)/9)
            strength=(.63+.47*SEQ['exposures'][k])*pulse
            if strength>.012:
                overlay=optic.point(lambda b:b*strength)
                if mode=='9.2':
                    echo=ImageChops.offset(layer,round(17*scale*math.sin(k*1.3+.9)),round(5*scale*math.cos(k)))
                    overlay=ImageChops.add(overlay,echo.point(lambda b:b*.063*strength))
                layer=ImageChops.screen(layer,overlay)
                tint=math.sin(k*1.79+.43)*strength*(.047 if mode=='9.2' else .012)
        if mode=='10.2':
            layer=layer.point(LIGHT_102)
        yield shade(layer,float(gain),tint)
