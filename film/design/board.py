"""Vector board with an orthographic camera, inlaid tiles and turned pawns."""
from .art import *
from collections import deque
from functools import lru_cache

TEAL=0x04AE7E; TANGERINE=0xFA672A; SIDE=0x725743; STONE=0x374C57
PIGMENTS=(TEAL,TANGERINE)
TILES=(0xF5E9CF,0xF4E7CB,0xF8ECD2,0xF5E8CF,0xF4E7CC,0xF8EBD1,0xF7EBD1)
STRIPE=(0x9DE1BC,0xFFB188)
def pawn(x,y,cell,i=0,tilt=20,hop=0,scale=1,opacity=1,ink=None):
    if opacity<.005 or scale<.005:return
    g=i==0
    S=cell*scale
    base=(TEAL if g else TANGERINE) if ink is None else ink
    deep=0x034639 if g else 0x932711
    shine=0x80F2C2 if g else 0xFFC789
    if ink is not None:deep=color(ink,INK,.65);shine=color(ink,WHITE,.6)
    sd=sin(radians(tilt));cd=cos(radians(tilt));z=max(.13,sd)
    with alpha(opacity):
        # Drop shadow and a small occlusion shadow.
        oval(x+.052*S+hop*.12,y+.065*S,.388*S,.364*cd*S,INK,.14)
        oval(x+.016*S+hop*.1,y+.032*S,.366*S,.353*cd*S,DARK,.28*max(.18,1-hop/(cell*.6)))
        cy=y-hop
        oval(x,cy,.352*S,.352*cd*S,deep)
        oval(x,cy-.076*S*z,.352*S,.357*cd*S,gradient((x-S*.35,cy),(x+S*.35,cy),[color(base,WHITE,.22),base,deep],[.04,.45,1]))
        oval(x,cy-.126*S*z,.335*S,.342*cd*S,radial((x-.13*S,cy-.12*S-.126*S*z),.51*S,[shine,base,deep],[0,.46,1]))
        oval(x,cy-.125*S*z,.318*S,.315*cd*S,shine,.84,max(1.0,.017*S))
        oval(x,cy-.14*S*z,.265*S,.26*cd*S,deep,.9)
        ay=cy-.65*S*z
        body=gradient((x-.27*S,cy),(x+.27*S,cy),[deep,base,shine,base,deep],[0,.16,.28,.52,.94])
        if z>.17:
            poly([(x-.26*S,cy-.15*S*z),(x-.11*S,cy-.40*S*z,x-.13*S,ay+.06*S,x-.16*S,ay),
                  (x+.16*S,ay),(x+.13*S,ay+.06*S,x+.11*S,cy-.4*S*z,x+.26*S,cy-.15*S*z),
                  (x+.19*S,cy-.15*S*z+.34*S*cd,x-.19*S,cy-.15*S*z+.34*S*cd,x-.26*S,cy-.15*S*z)],body)
        # Neck and domed head.
        oval(x,ay+.101*S*z,.206*S,.163*cd*S,deep)
        oval(x,ay+.072*S*z,.205*S,.169*cd*S,body)
        R=(.222+.027*(1-sd))*S
        circle(x,ay,R,radial((x-.089*S,ay-.117*S),.39*S,[shine,color(base,WHITE,.1),base,deep,color(deep,DARK,.22)],[0,.26,.46,.88,1]))
        oval(x-.085*S,ay-.116*S,.056*S,.034*S,WHITE,.56)
        circle(x+.013*S,ay-.15*S,.014*S,WHITE,.35)
def sq(p):
    if isinstance(p,str):return (ord(p[0])-97,int(p[1])-1)
    return p
def name(p):return chr(97+int(p[0]))+str(int(p[1])+1)
def aslist(v):return v.split() if isinstance(v,str) else list(v)
def barrier(m):
    a,b=sq(m)
    return [frozenset(((a+j,b),(a+j,b+1))) for j in (0,1)] if m[-1]=='h' else [frozenset(((a,b+j),(a+1,b+j))) for j in (0,1)]
@lru_cache(maxsize=256)
def paths(nx,ny,walls,src):
    bad={e for k in walls for e in barrier(k)}
    q=deque([sq(k) for k in src])
    path={p:[p] for p in q}
    while q:
        p=q.popleft()
        for a,b in [(0,1),(0,-1),(-1,0),(1,0)]:
            j=(p[0]+a,p[1]+b)
            if j in path or not (0<=j[0]<nx and 0<=j[1]<ny) or frozenset((p,j)) in bad:continue
            path[j]=path[p]+[j]
            q.append(j)
    return path
def dmap(nx,ny,walls,player):
    return paths(nx,ny,tuple(aslist(walls)),tuple((x,ny-1 if player==0 else 0) for x in range(nx)))
def shortest(nx,ny,walls,start,player):
    return list(reversed(dmap(nx,ny,walls,player).get(sq(start),[])))
@lru_cache(maxsize=400)
def position(history,w=7,h=7):
    a,b=chr(97+w//2)+'1',chr(97+w//2)+str(h)
    walls=[]
    for i,k in enumerate(history.split()):
        if len(k)==3:walls.append(k)
        elif i%2:b=k
        else:a=k
    return a,b,tuple(walls)

class Board:
    def __init__(self,x=1335,y=538,cell=105,w=7,h=None,rot=0,tilt=11,labels=False,dark=False):
        self.x=x;self.y=y;self.c=cell;self.w=w;self.h=h or w;self.rot=rot;self.tilt=tilt;self.labels=labels;self.dark=dark
        self.cr=cos(radians(rot));self.sr=sin(radians(rot));self.ct=cos(radians(tilt));self.st=sin(radians(tilt))
    @contextmanager
    def surface(self,z=0):
        with trans(self.x,self.y-z,1,sy=self.ct):
            canvas().rotate(self.rot)
            yield
    def loc(self,p):
        u,v=sq(p)
        return (u+.5-self.w*.5)*self.c,(self.h*.5-v-.5)*self.c
    def project(self,x,y):
        return self.x+x*self.cr-y*self.sr,self.y+(x*self.sr+y*self.cr)*self.ct
    def at(self,p):return self.project(*self.loc(p))
    def pair(self,m):
        x,y=sq(m)
        return self.at((x+.5,y+.5))
    def surface_board(self,colmap=None,showgoals=True,check=0,glint=0,build=1,shadow=True,labelc=None,gridded=True):
        S=self.c;X=S*self.w/2;Y=S*self.h/2;b=max(2.5,S*.10);g=S*.092
        thick=S*(.06+self.st*.18)
        if shadow:
            with self.surface(-thick-S*.12):
                rect(-X-b+S*.08,-Y-b,X*2+2*b,Y*2+2*b,blur(DARK,min(19,S*.20),.47 if self.dark else .25),S*.2)
        with self.surface(-thick):
            rect(-X-b,-Y-b,X*2+2*b,Y*2+2*b,0x102733,S*.17)
        with self.surface(-thick*.6):
            rect(-X-b,-Y-b,X*2+2*b,Y*2+2*b,0x886E4E,S*.17)
        with self.surface(-thick*.43):
            rect(-X-b,-Y-b,X*2+2*b,Y*2+2*b,0xB49A70,S*.17)
        with self.surface():
            rect(-X-b,-Y-b,X*2+2*b,Y*2+2*b,gradient((-X,-Y),(X,Y),[0x47535A,0x1B3541,0x1A2E3A]),S*.17)
            rect(-X-b*.8,-Y-b*.8,X*2+1.6*b,Y*2+1.6*b,0x95A4A3,S*.15,.38,max(1,S*.012))
            for j in range(self.h):
                for i in range(self.w):
                    x=-X+S*i+g*.5;y=-Y+S*j+g*.5
                    k=(i,self.h-j-1)
                    tone=TILES[(j*j+3*i+j*i*3)%len(TILES)]
                    goal=0 if j==0 else 1 if j==self.h-1 else -1
                    if showgoals and goal!=-1:tone=STRIPE[goal]
                    if check:tone=color(tone,0xF8ECD6 if (i+j)%2==0 else 0x719398,check)
                    if colmap:
                        t=colmap.get(k)
                        if t is None:t=colmap.get(name(k))
                        if isinstance(t,tuple):tone=color(tone,*t)
                        elif t is not None:tone=t
                    sz=S-g;rad=max(.5,S*.068 if gridded else S*.01)
                    if build<1:
                        part=spring((build*1.6-(i+j)*.78/(self.h+self.w-2))/.78)
                        if part<=.001:continue
                        x+=sz*(1-part)*.5;y+=sz*(1-part)*.5;sz*=part
                    rect(x+.004*S,y+S*.029,sz,sz,color(tone,0x614936,.62),rad)
                    rect(x,y,sz,sz,tone,rad)
                    if S>45:
                        ln((x+.09*S,y+.019*S),(x+sz-.09*S,y+.019*S),WHITE,max(1,.018*S),.59)
                        ln((x+.022*S,y+.09*S),(x+.022*S,y+sz-.10*S),WHITE,max(1,.012*S),.38)
                    if goal!=-1 and showgoals and S>=38:
                        yy=y+.08*sz if goal==0 else y+.92*sz
                        ln((x+.22*sz,yy),(x+.78*sz,yy),GREEN if goal==0 else RED,max(1,S*.033),.69)
            if self.labels:
                lc=labelc or (CHALK if self.dark else MUTE)
                sz=min(29,max(18,S*.27))
                for i in range(self.w):tc(chr(97+i),-X+(i+.5)*S,Y+b+thick+sz*1.55,sz,lc,'mono')
                for i in range(self.h):tc(i+1,-X-b-26,Y-(i+.5)*S+sz*.34,sz,lc,'mono')
            if glint:
                xx=mix(-X-200,X+200,glint)
                with clip(-X,-Y,2*X,2*Y):rect(xx-70,-Y,140,2*Y,gradient((xx-70,0),(xx+70,0),[0xFCFBEC,WHITE,0xFCFBEC],op=.13))
    def wall(self,m,col=0x354A7D,u=1,ghost=False,lift=0,scale=1,fade=1):
        if u<=.0001 or fade<=.001:return
        x,y=self.loc(m)
        S=self.c;x+=.5*S;y-=.5*S
        wid=S*1.966*scale;th=S*.190*scale
        hl=(.042+.23*self.st)*S*scale
        r=th*.29
        if ghost:
            with self.surface(lift),trans(x,y,1,0 if m[-1]=='h' else 90):
                ln((-wid*.47,0),(wid*.47,0),CHALK,th*1.40,fade*.9*ramp(u,0,.4))
                ln((-wid*.47,0),(wid*.47,0),col,th,fade*u,[S*.136,S*.212])
            return
        drop=(1-u)**2*S*.85+lift
        with alpha(fade*sat(u*2.7)):
            with self.surface(-.032*S),trans(x+.03*S,y+.04*S,1,0 if m[-1]=='h' else 90):
                rect(-wid*.50,-th*.68,wid,th*1.36,DARK,r,.27)
            for h,c in [(drop,color(col,DARK,.54)),(drop+hl*.5,color(col,DARK,.23)),(drop+hl,col)]:
                with self.surface(h),trans(x,y,1,0 if m[-1]=='h' else 90):
                    rect(-wid/2,-th/2,wid,th,c,r)
                    if c==col:
                        ln((-wid*.47,-th*.27),(wid*.47,-th*.27),color(col,WHITE,.50),max(1.,S*.016),.94)
                        # brass center pin
                        if S>42:circle(0,0,S*.024*scale,0xFFDF96)
    def pawn(self,p,player=0,hop=0,u=1,op=1):
        if p is None or u<=0:return
        pawn(*self.at(p),self.c,player,self.tilt,hop*self.c,u,op)
    def pawns(self,a=None,b=None):
        self.pawn(a,0);self.pawn(b,1)
    def move(self,a,b,i,u,jump=False):
        v=smooth(u)
        x,y=lerp(self.at(a),self.at(b),v)
        arc=sin(pi*v)
        if jump:x+=self.c*.39*arc
        pawn(x,y,self.c,i,self.tilt,self.c*(.92 if jump else .31)*arc,1+.12*arc)
    def route(self,items,c=GREEN,u=1,op=1,dash=False,sw=.086,head=True,dots=False,shift=0):
        pts=[self.at(k) for k in aslist(items)]
        if len(pts)<2 or op<=0 or u<=.001:return
        arrow(pts,c,max(3.,sw*self.c),u,op,[self.c*.15,self.c*.15] if dash else None,self.c*.21 if head else -1,shift=shift)
        if dots:
            for i,p in enumerate(pts):
                if i<u*(len(pts)-1)+.01:circle(*p,self.c*.072,c,op)
    def jump(self,a,b,c=GREEN,u=1,op=1,side=-1):
        p,q=self.at(a),self.at(b)
        arrow(bend(p,q,44,self.c*.16,self.c*.68*side),c,self.c*.072,u,op,None,self.c*.23,CHALK)
    def aim(self,p,c=GREEN,u=1,scale=1):
        x,y=self.at(p)
        oval(x,y,self.c*.38*scale,self.c*.38*self.ct*scale,c,u,self.c*.035)
    def draw(self,hist=None,a=None,b=None,walls=None,pieces=True,**kw):
        if hist is not None:a,b,walls=position(hist,self.w,self.h)
        self.surface_board(**kw)
        if walls:
            for w in aslist(walls):self.wall(w)
        if pieces:self.pawns(a,b)
        return self
    def replay(self,hist,turn,move_duration=.7,**kw):
        actions=aslist(hist)
        n=max(0,min(int(turn),len(actions)));u=sat((turn-n)/move_duration)
        a,b,ws=position(' '.join(actions[:n]),self.w,self.h)
        self.draw(a=a,b=b,walls=ws,pieces=False,**kw)
        k=actions[n] if n<len(actions) else None
        if k and len(k)==3:self.wall(k,u=u)
        for i,p in enumerate([a,b]):
            if n%2==i and k and len(k)==2:
                p1=sq(p);p2=sq(k)
                self.move(p,k,i,u,abs(p1[0]-p2[0])+abs(p1[1]-p2[1])>1)
            else:self.pawn(p,i)
        return a,b,ws
    def tint(self,p,c,op=1,r=.88):
        if op<=0:return
        with self.surface():
            x,y=self.loc(p);q=self.c*r
            rect(x-q*.5,y-q*.5,q,q,c,.065*self.c,op)
    def wallx(self,m,u=1):
        cx,cy=self.pair(m)
        circle(cx,cy,self.c*.216,RED,sat(u*2))
        cross(cx,cy,self.c*.143,CHALK,u,self.c*.052)
PUZZLE='d2 d6 d3 d5 c1v'
STEP=PUZZLE+' d4'
JUMP=STEP+' d5'
DRAW=JUMP+' c5h e5 e5h f5 f4v d3v d3 c2h c3 e5'
FENCE='e1 d6 e2 d5 d2 d4 d2h d3 c3v e3 c5v'
HARD='d2 d6 c5v d5 d4h e5 d3 f5 f4h f6 c3 c3h'
JOINT='d2 d6 d3 d5 b2h'
RACE='e2 e8 e3 e7 e4 e6 e5 e4 d5 e5 d6 f2h a3h d4h b5h e5h e6h h6h c7h e8h g8h b1v d1v h2v e4v f4v g5v c6v d6v a7v b7v d5'
PASSAGE='e2 f9 e3 g9 e4 h9 e5 i9 e6 h9 d6v i9 e6v h9 d8v i9 e8v h9 d5h i9'
