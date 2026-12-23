from .board import *
import re
def puzzle(s):
    t,p=s.t,s.p
    bg(DEEP)
    near=ease5(t/2.5)
    x=1365+8*(1-near)
    circgrid(x,540,435,CHALK,t,.085)
    b=Board(x,535,106-1*(1-near)+p*1.6,rot=-16+7*p-7*(1-near),tilt=28+10*(1-near)+3*cos(t/4),dark=True)
    label("The opening puzzle",115,130,CHALK,ORANGE)
    headline(["Which move","*wins?"],103,360,144,CHALK,ORANGE,757)
    a=s.a(1,'step',-.38,.48);g=s.a(1,'wall',-.55,.53)
    for j,(q,u) in enumerate([('Step forward',a),('Build behind you',g)]):
        if u>0:
            with trans(-15*(1-u),0):
                marker('AB'[j],142,666+j*108,TANGERINE if j==0 else GOLD,34,INK,u)
                text(q,203,684+j*108,58,CHALK,'body',op=u)
    note('7 × 7     /     Five walls each at the start',110,968,LIGHT)
    b.draw(hist=PUZZLE,colmap={'d4':(PEACH,a)},pieces=False)
    b.route('d5 d4',RED,a,sw=.106)
    b.wall('d6h',AMBER,ghost=True,u=g)
    b.pawns('d3','d5')
    pulse(*b.at('d5'),b.c*.64,t-.45,RED)
    for j in range(7):
        x1,y1=b.at((j,0))
        v=ramp(t,1.3+.08*j,.38)*(1-ramp(t,2.52+.08*j,.42))
        if v>0:oval(x1,y1+4,10,8,RED,v)
    pulse(*b.pair('d6h'),b.c*.82,t-5.67,AMBER)
    highlight(114,542,323,GOLD,s.a(2,'wins',-.25,.52),sw=8)
    fade=ramp(t,s.dur-.43,.55,ease)
    if fade>0:
        with trans(0,0,1,-9):
            rect(-320,1430-1580*fade,2300,1800,PAPER)
@lru_cache(maxsize=1)
def slatton():
    return [(q[0]+'×'+q[2],q[3:])for line in Path('../slatton.txt').read_text().splitlines() if (q:=line.split()) and q[0].isdigit()]
def dotmatrix(cx,cy,h,u=1,show=0,solved=0,dark=False):
    a=slatton()
    pitch=h/17;pitx=h/12.3;x0=cx-5*pitx+21;y0=cy-h/2+pitch*.59
    fg=CHALK if dark else INK
    for j in range(11):tc(j,x0+j*pitx,y0-pitch*.83,min(24,pitch*.68),fg,'mono',op=u)
    for ix,(n,vals) in enumerate(a):
        y=y0+pitch*ix
        tr(n,x0-pitx*.72,y+pitch*.21,pitch*.64,fg,'mono',op=sat(u*2.5-ix*.08))
        for j,k in enumerate(vals):
            x=x0+j*pitx
            d=sat((u*1.26-.68*ix/17-.31*j/11)*5)
            if d<=.001:continue
            if k=='?':
                pulse=sat(show*(1-solved))
                rect(x-pitch*.43,y-pitch*.43,.86*pitch,.86*pitch,color(PALE,GOLD,pulse),.18*pitch,1-solved)
                tc('?',x,y+pitch*.269,pitch*.80,INK,'bold',op=1-solved)
                if solved>0:circle(x,y,.37*pitch*solved,GREEN if not dark else MINT)
            else:
                col=([GREEN,RED,BLUE] if not dark else [MINT,ORANGE,SKY])[{'1':0,'2':1,'D':2}[k]]
                circle(x,y,pitch*.31*d,col,1-.42*show)
def title(s):
    t=s.t;bg()
    intro=out(t/.6)
    jump=s.a(2,'then',.15,.84)
    x=105
    label('A perfect-play investigation',x,122,INK,GREEN,intro)
    enter('The race to solve',x,323,90,INK,'main',intro,mw=870)
    enter('Quoridor',x-11,512,202,GREEN,'italic',out(t/.85),mw=924)
    highlight(x+17,567,770,ORANGE,s.a(0,2,.08,.54))
    q=s.a(1);m=s.a(1,'six',-.28,.65);sol=s.a(2,'filled',.05,.48)
    if q>0:
        with alpha((1-ramp(jump,0,.4))*q):
            cap('Grant Slatton    /    2026',x+8,734,MUTE,29)
            text('187 games',x+1,840,78,INK,'main')
            enter('6 gaps' if sol<.65 else '6 filled',x+492,840,78,RED if sol<.65 else GREEN,'main',m)
            circle(x+431,817,8,MUTE)
            text('grantslatton.com/solving-quoridor',x+7,960,31,MUTE,'small')
    if jump<1:
        with trans(350*jump,0):
            with alpha(1-jump):
                cap('Walls per player',1465,103,INK,26,anchor='c')
                dotmatrix(1465,549,749,ramp(t,.09,2.65),m,sol)
                for i,(col,n) in enumerate(((GREEN,'P1'),(RED,'P2'),(BLUE,'Draw'))):
                    xxx=1294+147*i
                    circle(xxx,980,11,col)
                    text(n,xxx+22,989,27,INK,'body')
    if jump>.001:
        with alpha(jump):
            b=Board(1460+245*(1-jump),550,87+3*jump,tilt=30,rot=-15+jump*4)
            b.draw(hist='',build=jump)
            headline('Next up|*Seven by seven',x+3,750,95,INK,RED,u=ramp(jump,.42,.55))
def rules(s):
    t=s.t;bg()
    b=Board(1345,516,107,rot=-5*(1-s.a(0,'first',0,2.)),tilt=17-7*s.a(1))
    v0=s.a(0,'first',-.25,.78);v1=s.a(0,'Orange',-.12,.66)
    step=s.u(1,'take',-.05,.65);wall=s.u(1,'wall',-.45,.47)
    both=s.a(2,'Both',-.18,.6)
    label('Rules    /    The race',108,116)
    if t<4.48:
        headline('Reach the|*other side.',102,309,134,INK,GREEN,760)
        for i,(word,col,g) in enumerate([('Green goes up',GREEN,v0),('Orange goes down',RED,v1)]):
            y=653+i*115
            with alpha(g):
                pawn(148,y-16,97,i,26)
                text(word,220,y,58,col,'body',mw=630)
        b.draw(hist='',pieces=False)
        b.route('d1 c1 c7',GREEN,v0,dash=True,shift=-t*35)
        b.route('d7 e7 e1',RED,v1,dash=True,shift=-t*35)
        b.pawns('d1','d7')
    else:
        b.surface_board()
        if t<11.35:
            headline('One turn,|*one action.',102,310,132,INK,GREEN,766)
            for i,(word,col,g) in enumerate([('Take a step',GREEN,s.a(1,2,-.25)),('Place a wall',RED,s.a(1,'or',-.20))]):
                y=652+i*111
                marker(str(i+1),143,y-19,col,36,CHALK,g)
                enter(word,210,y,63,INK,'body',g,605)
            enter('No crossing or overlapping',111,918,40,RED,'body',s.a(2),760)
            for a,dd in [('c4v',9.28),('d4h',10.27)]:
                q=ramp(t,dd,.18)*(1-ramp(t,dd+.83,.2))
                if q>0:
                    b.wall(a,RED,ghost=True,u=q)
                    b.wallx(a,q)
            for j in ('c','d'):
                q=s.a(1,'across',-.28)
                x,y=b.pair('c4h')
                cross(x+(-.5 if j=='c' else .5)*b.c,y-b.c*.12,21,RED,q,sw=7,op=q*(1-s.a(2)))
        else:
            headline('A path for|*each pawn.',102,306,124,INK,GREEN,790,u=s.a(2,'Both',-.28))
            for i,(line,c) in enumerate([('Green has a way through.',GREEN),('So does Orange.',RED)]):
                v=ramp(t,11.67+i*.88,.45)
                tick(145,637+i*102,34,c,v)
                enter(line,215,653+i*102,51,INK,'body',v,642)
            b.route('d2 e2 e6 e7',GREEN,s.a(2,'Both',0,1.13),dash=True,shift=-t*37)
            b.route('d7 c7 b7 b2 b1',RED,s.a(2,'players',.43,1.16),dash=True,shift=-t*37)
        if wall>0:b.wall('c4h',u=wall)
        b.pawn('d7',1)
        b.move('d1','d2',0,step)
        pulse(*b.at('d2'),61,t-5.67,GREEN)
    note('One turn = one action by one player',110,995)
def jump(s):
    t=s.t;bg(DEEP)
    label('Rules    /    Pawn contact',106,113,CHALK,MINT)
    # A close-up of the five central files of two positions.
    q=s.a(1,'block',-.26,.5)
    b=Board(1350,572,161,7,rot=-4+3*s.p,tilt=16,dark=True)
    with clip(897,0,1100,1080):
        b.surface_board(showgoals=False)
        up=s.u(0,'jump',-.15,.68);rev=s.u(1,delay=-.57,d=.49)
        a=s.a(0,'meet',-.16,.48)*(1-rev)
        j=s.a(1,'you',-.22,.92)
        dest=s.u(2,'actually',-.5,.82)
        b.tint('d6',GLOW,a*(1-q))
        if q>0:
            b.wall('d5h',u=q)
            cross(*b.at('d6'),37,RED,q)
        if a>0:b.jump('d4','d6',GREEN,a,side=1)
        for d,side in [('c5',-1),('e5',1)]:
            b.tint(d,GLOW,j)
            b.route(['d4','d5',d],GREEN,j,op=1-.6*dest if d=='e5' else 1)
        b.pawn('d5',1)
        if j>0:b.move('d4','c5',0,dest,True)
        else:b.move('d4','d6',0,up*(1-rev),True)
    if t<3.12:
        headline('Jump|*straight over.',104,348,119,CHALK,MINT,745)
        enter('The landing is open.',113,715,51,CHALK,'body',s.a(0,'can',-.06))
    else:
        headline('Blocked?|*Go around.',104,348,123,CHALK,MINT,744,u=q)
        enter('A wall can create',110,678,53,CHALK,'body',s.a(1,'landing'))
        enter('two sideways moves.',110,748,53,MINT,'body',s.a(1,'jump',-.2))
        highlight(109,793,536,MINT,s.a(2,'create',-.12),sw=6)
    cap('Close-up',110,980,LIGHT,28)
def proof(s):
    t=s.t;bg()
    label('Proof    /    Perfect play',108,109)
    headline('How can we prove|*Orange wins?',103,300,104,INK,RED,789)
    choose=s.a(1,'one',-.5,.59);allr=s.a(2,'every',-.98,1.6)
    for i,(txt,col,q) in enumerate([('One winning move',RED,s.a(1)),('Every legal reply',GREEN,s.a(2))]):
        y=630+i*121
        with alpha(q):
            pawn(156,y-11,104,i^1,21)
            text(txt,229,y,55,col,'body',mw=617)
    enter('Repeat until every branch is safe.',109,920,41,INK,'body',s.a(3),737)
    cx=1371
    pts=[(cx+191*j,338) for j in (-2,-1,0,1,2)]
    kids=[(cx+122*j,585) for j in range(-3,4)]
    for i,p in enumerate(pts):
        u=ramp(t,.24+.125*i,.68)
        col=RED if i==2 else color(INK,PALE,choose*.94)
        op=1 if i==2 else 1-choose*.66
        arrow(bez((cx,146),p),col,7,u,op,head=-1)
        circle(*p,29*spring(u),col,op)
    for i,p in enumerate(kids):
        u=ramp(t,4.87+.28*i,.56)
        arrow(bez(pts[2],p),GREEN,6,u,head=-1)
        circle(*p,29*spring(u),GREEN)
        tail=ramp(t,7.2+i*.18,.35)
        if tail:tick(*p,17,CHALK,tail,5)
        for j in (-1,0,1):
            v=ramp(t,10.03+.086*i+.05*j,.37)
            q=(p[0]+34*j,753)
            col=RED if j==[1,-1,0,-1,1,0,0][i] else EDGE
            if v:
                ln(p,lerp(p,q,v),col,4)
                circle(*q,10*v,col)
            if col==RED:
                for k in (-1,0,1):
                    a=ramp(t,11.01+.045*i+.04*k,.34)
                    z=(p[0]+k*29,877)
                    if a:ln(q,lerp(q,z,a),GREEN,3);circle(*z,8*a,GREEN)
    circle(cx,146,58,RED)
    pawn(cx,148,123,1,18)
    if choose:circle(cx,338,29,RED,choose);circle(cx,338,47,RED,choose,6);tick(cx,338,20,CHALK,choose,6)
    note('One visit means looking at a position once.',cx,990,MUTE,867,'c',ramp(t,2.64,.52))
def scale(s):
    t=s.t;bg(DEEP)
    label('The scale    /    My layout count',111,111,CHALK,GOLD)
    if t<7.38:
        v=s.a(1,'counted',-.24,1.94)
        b=Board(1365,554,84,9,rot=-9+6*s.p,tilt=27-11*s.p,dark=True)
        b.surface_board()
        a,o,walls=position(RACE,9,9)
        for j,m in enumerate(walls):b.wall(m,u=sat(v*23-j))
        b.pawns('e1','e9')
        enter('9 × 9',99,367,211,CHALK,'main',s.a(0),775)
        enter('10 walls each',108,487,96,GOLD,'italic',s.a(0,'ten',-.39),744)
        for i in range(20):
            j=i%10;k=i//10
            a=ramp(t,3.2+i*.047,.32)
            rect(112+68*j,582+88*k,53*a,66,MINT if k==0 else ORANGE,6,1-ramp(v,i/22,.08)*.82)
        enter('128 places for the first wall',109,893,46,CHALK,'body',s.a(1,'possible',-.26),766)
    else:
        q=ramp(t,7.38,.8)
        cap('Compatible layouts    /    Up to 20 walls',960,275,LIGHT,33,anchor='c')
        val='1,375,968,129,062,134,174,771'
        enter(val,960,440,109,CHALK,'main',q,1700,'c',dy=62)
        gg=s.a(1,'billion',-.42,.78)
        ln((960-740*gg,523),(960+740*gg,523),LIGHT,2,gg)
        enter('At 1,000,000,000 layouts per second',960,618,54,CHALK,'body',gg,1680,'c')
        n=s.a(1,"that's",-.34,.87)
        enter('43,600 years',960,846,181,GOLD,'italic',n,1610,'c',dy=86)
        note('Hypothetical listing time, before checking paths or placing pawns',960,989,LIGHT,1600,'c',n)
def frontier(s):
    t=s.t;bg()
    label('My count    /    7 × 7 with ten walls each')
    if t<9.25:
        headline('Can we skip|*impossible|*positions?',100,331,107,INK,GREEN,711,u=ramp(t,0,.62),gap=.999)
        enter('Keep only what the next row needs.',110,786,42,INK,'body',s.a(1,'combining',-.6),680)
        enter('Dynamic programming',110,872,35,MUTE,'mono',s.a(1,'same'),650)
        q=s.a(1,'scanned',-.1,3.52)
        for i,ws in enumerate(['a1h f2h','c1h d2h']):
            b=Board(1068+i*491,487,60)
            b.draw(walls=ws)
            y0=b.y+210-245*q
            with clip(b.x-210,y0,420,245*q):
                for j in range(4):
                    for k in range(7):b.tint((k,j),MINT,.53)
            ln((b.x-229,y0),(b.x+229,y0),RED,5,1,[13,12],-t*20)
            cap('Layout '+'AB'[i],b.x,216,MUTE,26,anchor='c')
            u=s.a(1,'same',-.68,.8)
            if u>0:
                arrow(bez((b.x,750),(1314,844)),GREEN,6,u,head=-1)
        enter('One shared count',1314,922,55,GREEN,'main',s.a(1,'same'),830,'c')
        note('Simplified scan. The full count also tracks pawns, supplies and connections.',110,1002,MUTE)
    else:
        a=s.a(2,'histories',-.55,.6)
        b=s.a(2,'eliminated',-.71,.7)
        cap('Reachable positions',960,279,MUTE,35,anchor='c')
        enter('676,229,374,993,066,014',960,467,137,INK,'main',a,1680,'c')
        ln((152,581),(1768,581),EDGE,2,a)
        enter('Extra positions removed',960,710,54,INK,'body',b,1590,'c')
        enter('1.15 per million',960,877,133,RED,'italic',s.a(2,'one',-.57),1620,'c',dy=51)
        note('Both paths open, no wall conflicts, then a check for a legal history.',960,997,MUTE,1520,'c',b)
def flood(s):
    t=s.t;bg()
    label('Grant Slatton    /    2026')
    b=Board(1348,542,107,rot=1.5*sin(t*.4),tilt=10)
    walls='c5h e5h b4v e2v c2h a3h'
    a='d2';o='d6'
    path=[dmap(7,7,walls,i) for i in (0,1)]
    f=s.a(0,'Flood',-.16,2.95)
    g=s.a(1,'Try',-.1,2.04)
    h=s.a(2,'bit',-.4,.89)
    highlightmap={}
    for k in path[0]:
        p=ramp(f*13,len(path[0][k])-.76,1)
        q=ramp(g*13,len(path[1][k])-.76,1)
        col=color(0xF5E9CF,GLOW,p)
        col=color(col,PEACH,q)
        highlightmap[k]=color(col,GLOW if k[0]+k[1]<6 else PEACH,h*.4)
    b.draw(a=a,b=o,walls=walls,colmap=highlightmap,showgoals=False)
    if f>.85:b.aim(a,GREEN,ramp(f,.85,.14),1.18)
    if g>.89:b.aim(o,RED,ramp(g,.89,.11),1.18)
    headline('Can each pawn|*get through?',104,305,104,INK,GREEN,758,u=ramp(t,0,.54))
    for j,(word,col,v,tt) in enumerate([('Top edge',GREEN,f,4.92),('Bottom edge',RED,g,7.95)]):
        y=576+j*132
        if v>0:
            with alpha(sat(v*5)):
                text(word,112,y,55,col,'main')
                bit=ramp(t,tt,.4)
                if bit:tick(542,y-22,33,col,bit)
                if h:letterbox(640,y-66,99,88,'1',col,CHALK,52,h)
    enter('Two lookups per candidate',109,891,48,INK,'body',s.a(2,'two',-.48),764)
    note('One stored bit per square and goal. Ignore the other pawn for this test.',110,994,MUTE,1620,op=h)
def mirror(s):
    t=s.t;bg()
    if t<7.42:
        label('Grant Slatton    /    Published techniques')
        if t<3.6:
            u=s.a(0,'flipped',-.43,.8)
            tc('Same problem, different view',960,275,87,INK,'main',1680)
            for side,hist in enumerate(['a1h c4 d3v','d1h c4 a3v']):
                b=Board(554+side*815,600,94,5,tilt=10)
                b.draw(hist=hist if side==0 or u>.5 else 'a1h c4 d3v')
            ln((960,331),(960,873),GREEN,3,1,[12,12])
            arrow([(849,540),(1051,540)],GREEN,8,u)
            arrow([(1072,649),(869,649)],GREEN,8,u)
            tc('Store the answer once. Reflect the moves when needed.',960,972,43,MUTE,'body')
        else:
            tc('Which move goes first?',960,296,105,INK,'main',1660)
            order=s.a(0,'promising',-.19,.76);de=s.a(0,'increasing',-.77,1.56)
            for j in range(6):
                x=mix(370+236*j,370+236*([1,2,3,0,4,5][j]),order)
                y=499-118*sin(order*pi)*(j==3)
                rect(x-100,y-63,200,126,GREEN if j==3 else PALE,15)
                tc(['a1h','e2v','b3h','d2','c1v','a2h'][j],x,y+20,61,CHALK if j==3 else INK,'mono')
            cap('Allow more turns',960,724,GREEN,28,op=sat(3*de),anchor='c')
            for i in range(5):
                v=sat(6*de-i);x=430+i*264
                if i:arrow([(x-186,847),(x-88,847)],MUTE,4,v,v)
                tc(i*2+2,x,885,92,INK,'main',op=v)
    else:
        label('Established method    /    Backward analysis')
        for i in range(7):
            x=330+210*i
            u=ramp(t,7.36+(6-i)*.32,.42)
            if u>0:
                circle(x,411,67*u,GREEN if i==6 else INK)
                tc(i+1,x,432,60,CHALK,op=u)
                if i!=6:arrow([(x+135,411),(x+76,411)],GREEN,7,u)
        headline('Work *backwards.'.replace(' *','|*'),960,655,134,INK,GREEN,1550,u=s.a(1,'established',-.7,.9),anchor='c',gap=.97)
        note('Earlier examples include Slatton, jh85 / smallgames and Not-Ethan / barricades.',960,980,MUTE,1650,'c')
