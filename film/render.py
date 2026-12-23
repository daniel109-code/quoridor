"""Frame-accurate offline scene renderer. Stream BGRx frames straight to libx264."""
from design.art import *
from timeline import timeline,CHAPTERS
from edit import cut
from design import opening
import sys,os,time,subprocess,importlib,traceback
mods=[opening]
for name in ['tables','families','races','strategy','endgame','details']:
    p=Path('design',name+'.py')
    if p.exists():mods.append(importlib.import_module('design.'+name))
TL=cut()
def draw(s,t,c):
    init(c)
    f=next((getattr(m,s.key) for m in mods if hasattr(m,s.key)),None)
    assert f is not None,s.key
    c.save()
    f(s.time(t))
    c.restore()
def sheet(sceneList,fracs=(.22,.55,.88),cols=3,width=508,out='preview/sheet.png',abs_times=False):
    w=width;h=round(w*9/16)
    n=len(sceneList)*len(fracs);height=(h+26)*math.ceil(n/cols)
    target=sk.Surface(w*cols,height);c=target.getCanvas()
    init(c);fill(WHITE)
    fs=sk.Surface(W,H)
    for k,key in enumerate(sceneList):
        s=TL[key]
        for j,p in enumerate(fracs):
            t=s.dur*p if not abs_times else p
            draw(s,t,fs.getCanvas())
            x=((k*len(fracs)+j)%cols)*w;y=((k*len(fracs)+j)//cols)*(h+26)
            init(c)
            c.drawImageRect(fs.makeImageSnapshot(),sk.Rect.MakeXYWH(x,y,w,h),sk.SamplingOptions(sk.FilterMode.kLinear))
            text(f'{s.index:02d}  {key}    {t:.1f} s',x+10,y+h+18,16,INK,'mono')
    target.makeImageSnapshot().save(out,sk.kPNG)
def outfile(key):return f'final/{TL[key].index:02d}-{key}.mp4'
def render(key,crf=16.5):
    s=TL[key];raw=np.zeros([H,W,4],np.uint8)
    surf=sk.Surface.MakeRasterDirect(sk.ImageInfo.MakeN32Premul(W,H),raw,raw.strides[0])
    c=surf.getCanvas()
    t0=time.perf_counter()
    outfile0=outfile(key)
    cmd=['ffmpeg','-hide_banner','-v','error','-y','-f','rawvideo','-s',f'{W}x{H}','-framerate',str(FPS),'-pix_fmt','bgra','-i','pipe:0','-an','-vcodec','libx264','-preset','veryfast','-threads','3','-crf',str(crf),'-x264-params','keyint=90:min-keyint=24:scenecut=40:aq-mode=2:aq-strength=0.76','-vf','scale=iw:ih:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-map_metadata','-1',outfile0]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as pipe:
        for i in range(s.count):
            draw(s,i/FPS/s.warp,c)
            pipe.stdin.write(memoryview(raw))
            if i==0:print(f'Beginning {key} ({s.count} frames)',flush=True)
        pipe.stdin.close()
        if pipe.wait()!=0:raise RuntimeError('video pipe failure')
    elapsed=time.perf_counter()-t0
    print(f'{key} · {s.count} frames · {s.count/elapsed:.1f} fps · {Path(outfile0).stat().st_size/1e6:.2f} MB',flush=True)
def pick(a):
    ks=list(TL)
    if ':' in a:return ks[slice(*[int(k) if k else None for k in a.split(':')])]
    elif a.isdigit():return [ks[int(a)]]
    return a.split(',')
if __name__=='__main__':
    args=sys.argv[1:]
    if args[0]=='sheet':
        fracs=tuple(map(float,args[2].split(','))) if len(args)>2 else (.22,.55,.88)
        sheet(pick(args[1]),fracs,int(args[3]) if len(args)>3 else 3,int(args[4]) if len(args)>4 else 508,abs_times='sec' in args)
    if args[0]=='one':
        s=sk.Surface(W,H)
        draw(TL[args[1]],float(args[2]),s.getCanvas())
        w=int(args[3]) if len(args)>3 else 960
        s.makeImageSnapshot().resize(w,round(w*9/16),sk.SamplingOptions(sk.FilterMode.kLinear)).save('preview/one.png',sk.kPNG)
    if args[0]=='render':
        for key in pick(args[1]):render(key)
    if args[0]=='test':
        s=sk.Surface(W,H)
        for key in pick(args[1]):
            sc=TL[key];timer=time.perf_counter();times=set(float(x) for x in np.linspace(.001,sc.dur-.001,35))
            times.update(sc.ts)
            for t in sorted(times):draw(sc,t,s.getCanvas())
            print(f'Tested {key}, {len(times)/(time.perf_counter()-timer):.1f} fps',flush=True)
