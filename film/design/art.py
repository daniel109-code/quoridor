"""Drawing system for The Quoridor Question. All geometry is original."""
from functools import lru_cache
import math, numpy as np, skia as sk
from pathlib import Path
from contextlib import contextmanager
from math import hypot, sin, cos, atan2, radians, pi, tau, exp, sqrt, floor
W=1920; H=1080; FPS=30; RATE=24000
# Paper, inks and pigment
INK=0x102938; MID=0x254655; DEEP=0x0D2636; DARK=0x081C29
MUTE=0x4C646A; LIGHT=0xA6BCBD
PAPER=0xF5F0E3; CHALK=0xFFF9E9; PALE=0xE6DFCC; EDGE=0xCDC7B5
GREEN=0x007656; MINT=0x57E3AC; GLOW=0xBCECD1
RED=0xC3451A; ORANGE=0xFF8044; PEACH=0xFFBE91
GOLD=0xFFCB58; AMBER=0xAE620F; YELLOW=0xFFDB86
BLUE=0x4768C9; SKY=0x89C6FF; MAUVE=0x9D596A
BLACK=0x000000; WHITE=0xFFFFFF
FONT={'main':'space700','reg':'space500','body':'grotesk680','bold':'grotesk800','mid':'grotesk500','serif':'serif590','italic':'serif760','mono':'DMMono-Medium','small':'DMMono-Regular'}
FACES={name:sk.Typeface.MakeFromFile('assets/'+v+'.ttf') for name,v in FONT.items()}
FACES['extra']=sk.Typeface.MakeFromFile('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
def sat(u):return 0. if u<0 else (1. if u>1 else u)
def smooth(u):u=sat(u);return u*u*(3-2*u)
def ease(u):
    u=sat(u)
    return 4*u*u*u if u<.5 else 1-4*(1-u)**3
def out(u):u=sat(u);return 1-(1-u)**3
def spring(u):return 1+(2.2*(sat(u)-1)+1.2)*(sat(u)-1)**2
def ease5(u):u=sat(u);return u**3*(10+u*(6*u-15))
def ramp(t,a=0,d=.6,f=smooth):return f((t-a)/max(d,.0001))
def mix(a,b,u):return a+(b-a)*u
def lerp(a,b,u):return (mix(a[0],b[0],u),mix(a[1],b[1],u))
def color(a,b,t=.5):
    u=sat(t)
    return sum(int(((a>>s)&255)*(1-u)+((b>>s)&255)*u+.5)<<s for s in (0,8,16))
def argb(c,op=1.):return int(c)|int(round(255*sat(op)))<<24
def paint(c,op=1.,sw=0,aa=True):
    p=sk.Paint(AntiAlias=aa,Color=argb(c,op))
    if sw>0:
        p.setStyle(sk.Paint.kStroke_Style);p.setStrokeWidth(sw)
        p.setStrokeCap(sk.Paint.kRound_Cap);p.setStrokeJoin(sk.Paint.kRound_Join)
    return p
def drawpen(c,op=1.,sw=0):return c if isinstance(c,sk.Paint) else paint(c,op,sw)
def gradient(p,q,colors,marks=None,op=1):
    return sk.Paint(AntiAlias=True,Shader=sk.GradientShader.MakeLinear([p,q],[argb(c,op) for c in colors],marks))
def radial(p,r,colors,marks=None,op=1):
    return sk.Paint(AntiAlias=True,Shader=sk.GradientShader.MakeRadial(p,max(.01,r),[argb(c,op) for c in colors],marks))
def glow(p,r,c,opacity=1):
    shader=sk.GradientShader.MakeRadial(p,r,[argb(c,opacity),argb(c,0)])
    circle(*p,r,sk.Paint(AntiAlias=True,Shader=shader))
def blur(c,sigma,opacity=1):
    p=paint(c,opacity)
    p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle,sigma,False))
    return p
def init(cv):
    global C
    C=cv
def canvas():return C
def fill(c):
    if isinstance(c,sk.Paint):C.drawPaint(c)
    else:C.clear(argb(c))
def rect(x,y,w,h,c,r=0,op=1,sw=0):
    if w<.02 or h<.02 or op<=0:return
    q=sk.Rect.MakeXYWH(x,y,w,h);p=drawpen(c,op,sw)
    if r:C.drawRoundRect(q,r,r,p)
    else:C.drawRect(q,p)
def oval(x,y,rx,ry,c,op=1,sw=0):
    if op<=0 or rx<=.01 or ry<=.01:return
    C.drawOval(sk.Rect.MakeLTRB(x-rx,y-ry,x+rx,y+ry),drawpen(c,op,sw))
def circle(x,y,r,c,op=1,sw=0):
    if op>0 and r>.02:C.drawCircle(x,y,r,drawpen(c,op,sw))
def ln(a,b,c,sw=4,op=1,dash=0,shift=0):
    if op<=0 or sw<.01:return
    p=drawpen(c,op,sw)
    if dash:
        if isinstance(dash,(float,int)):dash=[dash,dash*.8]
        p.setPathEffect(sk.DashPathEffect.Make(dash,shift))
    C.drawLine(*a,*b,p)
def shape(pts):
    path=sk.Path()
    path.moveTo(*pts[0])
    for xy in pts[1:]:
        if len(xy)==2:path.lineTo(*xy)
        elif len(xy)==4:path.quadTo(*xy)
        else:path.cubicTo(*xy)
    return path
def poly(pts,c,sw=0,op=1,close=True,dash=None,shift=0):
    if op<=0 or len(pts)<2:return
    q=shape(pts)
    if close:q.close()
    p=drawpen(c,op,sw)
    if dash:p.setPathEffect(sk.DashPathEffect.Make(dash,shift))
    C.drawPath(q,p)
def seg(pts,progress):
    p=sat(progress)
    if p>=1:return pts
    lengths=[hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(pts,pts[1:])]
    d=sum(lengths)*p
    points=[pts[0]]
    for (a,b),length in zip(zip(pts,pts[1:]),lengths):
        if d<length:
            points.append(lerp(a,b,d/length));return points
        d-=length
        points.append(b)
        if d<=.0001:return points
    return points
def arc(x,y,r,a,b,c,sw=4,op=1):
    if op>0 and a!=b:C.drawArc(sk.Rect.MakeLTRB(x-r,y-r,x+r,y+r),a,b-a,False,paint(c,op,sw))
def arrowtip(x,y,a,c,size=20,op=1):
    def p(i,j):return (x+i*cos(a)-j*sin(a),y+i*sin(a)+j*cos(a))
    poly([p(size*.25,0),p(-size*.84,size*.62),p(-size*.62,0),p(-size*.84,-size*.62)],c,0,op)
def arrow(pts,c,sw=7,u=1,op=1,dash=None,head=0,outline=None,shift=0):
    if u<=.005 or op<=0 or len(pts)<2:return
    if len(pts)==2:pts=list(pts)
    pts=seg(pts,u)
    a,b=pts[-2:];t=atan2(b[1]-a[1],b[0]-a[0])
    if outline is not None:poly(pts,outline,sw+5,op*.86,False,dash,shift)
    poly(pts,c,sw,op,False,dash,shift)
    if head!=-1:arrowtip(*b,t,c,(head or sw*2.35)*ramp(u,0,.18),op)
def bend(a,b,n=40,lob=100,dx=0):
    return [(mix(a[0],b[0],t/n)+sin(pi*t/n)*dx,mix(a[1],b[1],t/n)-sin(pi*t/n)*lob) for t in range(n+1)]
def bez(a,b,h=0,n=48):
    if not h:h=(b[0]-a[0])*.48
    return [(a[0]*(1-smooth(u))+b[0]*smooth(u)+h*3*u*(1-u)*(1-2*u),mix(a[1],b[1],smooth(u))) for u in [t/n for t in range(n+1)]]
@contextmanager
def trans(x=0,y=0,sc=1,rot=0,sy=None):
    C.save();C.translate(x,y)
    if rot:C.rotate(rot)
    if sc!=1 or sy is not None:C.scale(sc,sc if sy is None else sy)
    try:yield
    finally:C.restore()
@contextmanager
def alpha(u,box=None):
    if u>=.999:yield;return
    if u<=.001:
        C.save();C.clipRect(sk.Rect.MakeEmpty())
    else:C.saveLayerAlpha(sk.Rect.MakeXYWH(*box) if box else None,round(255*sat(u)))
    try:yield
    finally:C.restore()
@contextmanager
def clip(x,y,w,h):
    C.save()
    C.clipRect(sk.Rect.MakeXYWH(x,y,max(0,w),max(0,h)))
    try:yield
    finally:C.restore()
@lru_cache(maxsize=600)
def font(face,size):
    f=sk.Font(FACES[face],size)
    f.setEdging(sk.Font.Edging.kAntiAlias)
    f.setHinting(sk.FontHinting.kNone)
    f.setSubpixel(True)
    f.setLinearMetrics(True)
    return f
@lru_cache(maxsize=5000)
def glyphs(s,size,face,spacing):
    f=font(face,size)
    gl=f.textToGlyphs(s)
    if 0 in gl and face!='extra':
        f=font('extra',size);gl=f.textToGlyphs(s)
    kern=spacing if spacing is not None else {'main':-.043,'body':-.019,'bold':-.027,'italic':-.038,'serif':-.029,'reg':-.022}.get(face,0)*size
    widths=f.getWidths(gl)
    px=0;xx=[]
    for a in widths:xx.append(px);px+=a+kern
    return sk.TextBlob.MakeFromPosTextH(s,xx,0,f),px-kern
def width(s,size,face='main',spacing=None):
    if not str(s):return 0
    return glyphs(str(s),size,face,spacing)[1]
def text(s,x,y,size,c=INK,face='main',anchor='l',mw=None,op=1,spacing=None,sw=0):
    if op<=.003 or not str(s):return 0
    b,w=glyphs(str(s),size,face,spacing)
    k=min(1.,mw/w) if mw and w>0 else 1
    dx=0 if anchor=='l' else (-w if anchor=='r' else -w/2)
    if k<1:
        with trans(x,y,k):C.drawTextBlob(b,dx,0,drawpen(c,op,sw))
    else:C.drawTextBlob(b,x+dx,y,drawpen(c,op,sw))
    return w*k
def tc(s,x,y,size,c=INK,face='main',mw=None,op=1,spacing=None):
    return text(s,x,y,size,c,face,'c',mw,op,spacing)
def tr(s,x,y,size,c=INK,face='main',mw=None,op=1,spacing=None):
    return text(s,x,y,size,c,face,'r',mw,op,spacing)
def enter(s,x,y,size,c=INK,face='main',u=1,mw=None,anchor='l',dy=36,spacing=None):
    p=sat(u)
    if p<.001:return
    text(s,x,y+dy*(1-out(p)),size,c,face,anchor,mw,smooth(p*1.6),spacing)
def headline(lines,x,y,size=98,c=INK,accent=GREEN,mw=800,u=1,gap=.98,anchor='l'):
    if isinstance(lines,str):lines=lines.split('|')
    for i,line in enumerate(lines):
        spec=line.startswith('*')
        enter(line.lstrip('*'),x,y+i*size*gap,size,accent if spec else c,'italic' if spec else 'main',sat(u*1.35-i*.16) if u<1 else 1,mw,anchor)
def cap(s,x,y,c=INK,size=28,op=1,mw=None,anchor='l'):
    return text(s.upper(),x,y,size,c,'mono',anchor,mw,op,size*.05)
def label(s,x=110,y=110,c=INK,accent=GREEN,u=1,mw=1000):
    for i in [0,1]:
        k=sat(u*1.45-i*.35)
        a=(x+12*i,y);b=(x+12*i+12,y-23)
        if k>.01:ln(a,lerp(a,b,k),accent,6)
    cap(s,x+49,y,c,28,sat(u*1.5-.25),mw-49)
def note(s,x=110,y=989,c=MUTE,mw=1640,anchor='l',op=1):
    text(s,x,y,28,c,'body',anchor,mw,op)
def meter(x,y,w,h,val,col=GREEN,rest=PALE,rounding=3):
    rect(x,y,w,h,rest,rounding);rect(x,y,w*sat(val),h,col,rounding)
def tick(x,y,r,c=GREEN,u=1,sw=0,op=1):
    if u<=.001:return
    pts=[(x-r*.85,y),(x-r*.24,y+.58*r),(x+r*.85,y-r*.62)]
    poly(seg(pts,u),c,sw or .25*r,op,False)
def cross(x,y,r,c=RED,u=1,sw=0,op=1):
    for i in range(2):
        a,b=((x-r*.72,y-r*.72*(1-2*i)),(x+r*.72,y+r*.72*(1-2*i)))
        v=sat(1.6*u-.55*i)
        if v>0:ln(a,lerp(a,b,v),c,sw or r*.27,op)
def marker(n,x,y,c,r=31,fill=CHALK,op=1):
    circle(x,y,r,c,op);tc(str(n),x,y+r*.41,r*1.24,fill,'bold',r*1.7,op)
def highlight(x,y,w,c,u=1,op=1,sw=9):
    if u<.001:return
    poly(seg([(x+w*t/25,y-6*sin(pi*t/25)+1*sin(t*.4)) for t in range(26)],u),c,sw,op,False)
def letterbox(x,y,w,h,s,col=GREEN,fg=CHALK,sz=31,op=1,r=7):
    rect(x,y,w,h,col,r,op);tc(s,x+w/2,y+h*.5+sz*.34,sz,fg,'mono',w-24,op)
def grid(x,y,n,ncol,dx,dy,r,colorfn,prog=1,mode='sq',border=None):
    for i in range(n):
        xx=x+(i%ncol)*dx;yy=y+(i//ncol)*dy
        q=sat((prog*(n+3)-i)*.25)
        if q<=.01:continue
        col=colorfn(i) if callable(colorfn) else colorfn
        if mode=='dot':circle(xx,yy,r*q,col)
        else:rect(xx-r*q,yy-r*q,2*r*q,2*r*q,col,min(5,r*.2))
        if border is not None:rect(xx-r,yy-r,2*r,2*r,border,4,1,1.5)
@lru_cache(maxsize=7)
def tex(c):
    # Film stock with a soft vignette and fine, static paper flecks.
    y,x=np.ogrid[0:H,0:W]
    vignette=((x/W-.44)**2+(y/H-.38)**2).astype('f')
    noise=np.random.RandomState(24).standard_normal((H,W)).astype('f')
    dark=(c in (INK,DEEP,DARK,MID))
    shift=(.26-vignette)*(24 if dark else 15)+noise*(2.5 if dark else 2.65)
    rgba=np.empty((H,W,4),dtype='uint8')
    for i in range(3):rgba[:,:,i]=np.clip(((c>>(i*8))&255)+shift,0,255)
    rgba[:,:,3]=255
    return sk.Image.fromarray(rgba,colorType=sk.kBGRA_8888_ColorType,copy=True)
def bg(c=PAPER):C.drawImage(tex(c),0,0)
def ring(x,y,r,c,u=1,op=1):
    arc(x,y,r,-90,360*sat(u)-90,c,5,op)
def pulse(x,y,r,t,c=GREEN):
    if 0<=t<1:
        circle(x,y,r*(.5+.7*out(t)),c,.7*(1-t),5-3*t)
def circgrid(cx,cy,r,color1,clock,op=.1):
    for i in range(5):circle(cx,cy,r*(.68+.17*i),color1,op,1.6)
    for i in range(64):
        t=i*tau/64+clock*.017
        ln((cx+r*cos(t),cy+r*sin(t)),(cx+(r+(25 if i%4==0 else 12))*cos(t),cy+(r+(25 if i%4==0 else 12))*sin(t)),color1,op=op*1.4,sw=2.2)
