#!/usr/bin/env python3
"""Offline 60 Hz title compositor. No shell expansion, no network calls."""
import argparse, json, shutil, subprocess, sys, tempfile
from contextlib import ExitStack, contextmanager
from pathlib import Path
sys.dont_write_bytecode=True
from letters import ASSETS, FADE, RESAMPLE, Image, ImageChops, ease, moving, normalize

LAYERS=ASSETS/'layers'
MODES=('10.2','9.1','9.2')
N=1403

@contextmanager
def layer(name, size, scale, count):
    w,h=(int(i*scale) for i in size)
    cmd=['ffmpeg','-nostdin','-loglevel','error','-threads','2','-i',str(LAYERS/name),
         '-frames:v',str(count),'-filter_threads','2','-vf',f'scale={w}:{h}:flags=lanczos','-pix_fmt','rgb24','-f','rawvideo','-']
    proc=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    def read():
        buf=proc.stdout.read(w*h*3)
        if len(buf)!=w*h*3: raise RuntimeError(f'Incomplete layer {name}')
        return Image.frombytes("RGB",(w,h),buf)
    try:
        yield read
        if proc.wait(): raise RuntimeError(f'Error decoding {name}')
    finally:
        proc.stdout.close()
        if proc.poll() is None: proc.terminate()
        proc.wait()

def frames(title,mode,scale,signature):
    size=(int(1920*scale),int(780*scale))
    black=Image.new("RGB",size)
    with ExitStack() as stack:
        if mode=='10.2': gold=stack.enter_context(layer('threads.mp4',(1920,780),scale,1195))
        if mode=='9.1':
            with Image.open(LAYERS/'stars.png') as src: stars=src.convert("RGB").resize(size,RESAMPLE)
        end=1320 if mode=='9.1' else 1195
        for n,img in enumerate(moving(title,mode,scale)):
            if mode=='10.2' and n<end: bg=gold()
            if img is None:
                yield black
                continue
            if mode=='9.1':
                bg=stars if n>=110 else Image.blend(black,stars,ease((n-6)/104))
                img=ImageChops.screen(img,bg)
            if signature and n>=919:
                if n==919: fire=stack.enter_context(layer('ember.mp4',(840,326),scale,end-919))
                pen=fire()
                x,y=int(540*scale),int(454*scale)
                box=(x,y,x+pen.width,y+pen.height)
                img.paste(ImageChops.screen(img.crop(box),pen),(x,y))
            if mode=='9.1':
                if n>=1134: img=Image.blend(black,img,float(FADE[n]))
            else:
                if n>=1169: img=Image.blend(black,img,ease((1195-n)/26))
                if mode=='10.2': img=ImageChops.screen(img,bg)
            yield img

def encode(args,mode,file):
    scale=.5 if args.preview else 1
    w,h=int(1920*scale),int(780*scale)
    height=int(1012*scale)
    cmd=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-s',f'{w}x{h}',
         '-pix_fmt','rgb24','-framerate','60','-i','-']
    if args.silent: cmd+=['-an']
    elif args.audio:
        cmd+=['-i',str(args.audio.resolve()),'-map','0:v','-map','1:a:0','-c:a','aac',
              '-b:a','192k','-af','apad,atrim=duration=23.4986,afade=t=out:st=21:d=1']
    else:
        cmd+=['-i',str(LAYERS/'score.m4a'),'-map','0:v','-map','1:a:0','-c:a','copy']
    cmd+=['-filter_threads','2','-vf',f'pad={w}:{height}:0:(oh-ih)/2:black,scale=out_color_matrix=bt709,format=yuv420p',
          '-c:v','libx264','-threads','4','-preset','veryfast','-crf','13','-color_primaries','bt709',
          '-color_trc','bt709','-colorspace','bt709','-map_metadata','-1','-map_chapters','-1',
          '-movflags','+faststart',str(file)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for i,im in enumerate(frames(args.title,mode,scale,not args.no_signature)):
            p.stdin.write(im.tobytes())
            if i%300==0: print(mode,i,'/',N,flush=True)
        p.stdin.close()
        if p.wait(): raise RuntimeError('FFmpeg encoding failed')
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(file)]))['streams']
    v=next(s for s in meta if s['codec_type']=='video')
    if (int(v['nb_frames']),v['width'],v['height'],v['avg_frame_rate'])!=(N,w,height,'60/1'):
        raise RuntimeError('Incomplete video')
    if not args.silent and not any(s['codec_type']=='audio' for s in meta):
        raise RuntimeError('Missing audio')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--title',type=normalize,required=True)
    ap.add_argument('--version',choices=MODES+('all',),default='10.2')
    ap.add_argument('--out',type=Path,default=Path('output'),help='Destination directory')
    ap.add_argument('--preview',action='store_true',help='960x506, same timeline')
    ap.add_argument('--no-signature',action='store_true')
    group=ap.add_mutually_exclusive_group()
    group.add_argument('--audio',type=Path,help='Local music file starting at 0 seconds')
    group.add_argument('--silent',action='store_true')
    args=ap.parse_args()
    if args.audio and not args.audio.is_file(): ap.error('Audio file not found')
    if not all(shutil.which(x) for x in ('ffmpeg','ffprobe')): ap.error('Install FFmpeg and ffprobe')
    args.out.mkdir(parents=True,exist_ok=True)
    modes=MODES if args.version=='all' else (args.version,)
    results=[args.out/('intro-'+m+'.mp4') for m in modes]
    if any(f.exists() for f in results): ap.error('Output already exists. Choose a fresh --out directory.')
    with tempfile.TemporaryDirectory(dir=args.out) as tmp:
        for mode,out in zip(modes,results):
            tmpfile=Path(tmp)/out.name
            encode(args,mode,tmpfile)
            tmpfile.replace(out)
            print(out,flush=True)

if __name__=='__main__':
    main()
