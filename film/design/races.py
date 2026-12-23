from .board import *

def distance(s):
    t=s.t;bg(DEEP)
    label('My race tests    /    A counterexample',109,115,CHALK,ORANGE)
    b=Board(1363,523,86+3*sin(pi*s.p),9,tilt=14-10*s.p,rot=-4+4*smooth(s.p),dark=True)
    a,o,w=position(RACE,9,9)
    b.draw(a=a,b=o,walls=w,pieces=False)
    if t<6.36:
        headline('Who gets|*there first?',105,357,123,CHALK,ORANGE,776)
        enter('20,799',104,742,151,GOLD,'main',s.a(0,"twenty",-.43),770)
        enter('errors from counting steps alone',113,827,41,CHALK,'body',s.a(0,'wrong',-.37),775)
        note('Tested on 1,210,326 positions with both supplies empty.',110,991,LIGHT,1055,op=s.a(0,'wrong'))
        b.pawns(a,o)
        for k,x in enumerate([a,o]):
            pulse(*b.at(x),55,t-.38-.55*k,GOLD)
    else:
        intro=s.a(1,'eight',-.45,1.31)
        orange=s.a(1,'Orange',-.24,1.1)
        j=s.a(2,"green",-.25,.57)
        headline('Count the|*open steps.',105,296,106,CHALK,MINT,757)
        for i,(tag,n,c,v) in enumerate([('Green',8,MINT,intro),('Orange',5,ORANGE,orange)]):
            y=545+i*139
            q=sat(v*3)
            enter(tag,110,y,57,c,'main',q,239)
            for k in range(n):
                rect(378+k*52,y-43,40,44,c,5,sat(v*n-k))
            tr(n,875,y,63,c,'mono',op=q)
        if j<1:
            for start,i,col,v in [(a,0,GREEN,intro),(o,1,RED,orange)]:
                route=shortest(9,9,w,start,i)
                b.route(route,col,v,op=1-j,dots=True,sw=.086)
        if j>0:b.tint('c5',MINT,j)
        u=s.u(2,'sideways',-.16,.86)
        b.route('d6 d5 c5',GREEN,s.a(2,delay=.2,d=.78),sw=.10)
        b.pawn(o,1)
        v=smooth(u)
        x,y=lerp(b.at(a),b.at('c5'),v)
        pawn(x,y,b.c,0,b.tilt,69*sin(pi*v),1+.15*sin(pi*v))
        pulse(*b.at('c5'),62,s.r(2,'jump')-.14,MINT)
        enter('Green wins.',105,884,95,MINT,'italic',j,726)
        enter('Only the jump to c5 wins here.',113,990,38,CHALK,'body',s.a(2,'only',-.12),784)

def contact(s):
    t=s.t;bg()
    label('My race tests    /    Possible contact')
    if t<7.24:
        b=Board(1351,523,105,tilt=11)
        b.draw(walls='d4h',pieces=False)
        routes=['d2 d3 d4 c4 c5 c6 c7','d2 d3 c3 c4 c5 c6 c7','d2 c2 c3 c4 c5 c6 c7']
        for k in [name(k)for k,v in paths(7,7,('d4h',),('e6',)).items() if len(v)<=4]:
            d=len(paths(7,7,('d4h',),('e6',))[sq(k)])-1
            if d<=3:b.tint(k,PEACH,ramp(t,.28+d*.51,.46)*.84)
        q=s.a(0,"sharing",-.49,1.)
        for i,a in enumerate(routes):b.route(a,GREEN,ramp(t,.11 if not i else 3.14+i*.52,1.18),op=.89,sw=.082)
        b.pawns('d2','e6')
        b.aim('c5',RED,s.a(0,'meet',-.17,.53)*(1-q),.91)
        if t>=4:
            for i,k in enumerate(['c4','c5','c6','c7']):
                b.tint(k,TEAL,.42*ramp(t,4.55+.25*i,.42))
                pulse(*b.at(k),70,t-5.3-.16*i,GREEN)
        headline('Where can the|*pawns meet?',103,298,107,INK,GREEN,798)
        for j,(word,col,q0) in enumerate([('Shortest paths',GREEN,.52),('Orange can reach',RED,1.45),('Shared section',TEAL,4.86)]):
            y=557+j*102;v=ramp(t,q0,.53)
            if j==1:circle(145,y-14,22,PEACH,v)
            else:ln((119,y-16),(173,y-16),col,10,v)
            enter(word,219,y,48,INK,'body',v,635)
        note('A fixed layout. Contact can force a jump past a turn in the route.',110,986,MUTE)
    else:
        tc('What the tests could settle',960,254,93,INK,'main',1620)
        for j,(tag,n,col,d) in enumerate([('Short-race rule',695346,BLUE,7.45),('Contact test',1184706,GREEN,8.48)]):
            y=348+221*j
            q=ramp(t,d,1.32)
            if q>0:
                text(tag,174,y+47,50,INK,'body')
                tr(f'{round(n*q):,}',1720,y+44,50,col,'mono')
                meter(173,y+79,1544,59,q*n/1210326,col,PALE,5)
                if j==0:
                    text('9 × 9   /   Favor the nearer pawn within four steps. At four, check for a jump to three.',175,537,30,MUTE,'body',mw=1564,op=q)
        v=s.a(1,'ninety',-.34,.66)
        enter('97.9%',170,923,133,GREEN,'main',v,546)
        enter('of 1,210,326 tested positions',674,870,48,INK,'body',v,1052)
        enter('Every decision matched full backward analysis.',674,948,41,GREEN,'body',s.a(1,'every',-.22),1066)
        note('Both players were out of walls. The two tests overlap.',960,1023,MUTE,1620,'c',v)

def race(s):
    t=s.t;bg()
    label('My race result    /    Opponent out of walls')
    tc('How much of a lead is safe?',960,253,95,INK,'main',1660)
    for j in [0,1]:
        x=530+j*859
        v=ramp(t,.4 if j==0 else 6.05,.48)
        if v<=0:continue
        with alpha(v):
            tc(['You move first','They move first'][j],x,393,52,INK,'body')
            for k in (0,1):
                y=518+k*94
                pawn(x-345,y,96,k,15)
                n=3 if not k else 6+j
                for m in range(7):
                    col=GREEN if not k else RED
                    u=ramp(t,(.55 if j==0 else 6.2)+.54*k+.14*m,.38)
                    rect(x-267+82*m,y-36,71,71,PALE,7)
                    if m<n:rect(x-267+82*m,y-36,71,71,col,7,u)
                tc(n,x+366,y+17,54,col,'mono')
            q=ramp(t,2.88+4.27*j,.56)
            left=x-267+82*3;right=x-267+82*(6+j)-11
            poly([(left,680),(left,699),(right,699),(right,680)],GREEN,5,q,False)
            enter(str(3+j)+' steps ahead',x,844,82,GREEN,'italic',q,773,'c')
    ln((960,324),(960,884),EDGE,2,s.a(1,delay=-.47))
    if t<8.88:note('Count the shortest walk through open edges, ignoring the other pawn.',960,982,MUTE,1520,'c')
    else:enter('A smaller lead can win, but it no longer guarantees victory.',960,984,44,RED,'body',s.a(1,'Neither',-.15),1680,'c')

def shuttle(s):
    t=s.t;bg()
    label('My delaying strategy    /    Square colors')
    b=Board(1360,515,86,9,tilt=9)
    b.surface_board(showgoals=False,check=s.a(0,'board',-.38,.79))
    j=s.u(1,'jump',-.37,.69);f=s.u(1,'steps',-.17,.63)
    g=s.u(2,'two',-.45,.57);h=s.u(2,'ordinary',-.03,.58)
    if t<7.05:
        headline('After the|*first jump',103,308,116,INK,GREEN,791)
        b.jump('e3','e5',GREEN,ramp(t,1.34,.83),1-ramp(t,3.8,.67),1)
        b.route('e4 e3',RED,s.a(1,'defender',-.15,.6),op=1-ramp(t,5.75,.43))
        b.move('e3','e5',0,j,True)
        b.move('e4','e3',1,f)
        enter('Follow the jumper back',111,612,47,INK,'body',s.a(1,'defender',-.12),790)
        enter('to its takeoff square.',111,676,47,INK,'body',s.a(1,'steps',-.19),790)
    else:
        headline('One step|*each',103,308,116,INK,GREEN,791)
        b.move('e5','e6',0,g)
        b.move('e3','e4',1,h)
        enter('Matching colors again.',112,612,52,INK,'body',s.a(2,'still',-.22),779)
        enter('No jump available.',112,686,52,GREEN,'body',s.a(2,'neighboring',-.08),779)
    for i,(u,n) in enumerate([(g,0),(h,1)]):
        x=263+i*287;y=841
        v=ramp(t,4.8+.28*i,.52)
        if v:
            c=color(0xF8ECD6,0x719398,u)
            rect(x-73,y-73,146,146,INK,11,v)
            rect(x-67,y-67,134,134,c,8,v)
            pawn(x,y+7,131,n,12,opacity=v)
    tc('=' if abs(g-h)<.05 else '≠',404,874,88,GREEN if abs(g-h)<.05 else RED,'extra',op=ramp(t,5.96,.3))
    for k in ['e3','e5']:
        pulse(*b.at(k),54,t-5.55,GREEN)
    for k in ['e4','e6']:
        pulse(*b.at(k),54,t-8.6,GREEN)
    note('At the start of Green’s turn, neighboring squares always have different colors.',110,996,MUTE)
def reserve(s):
    t=s.t;bg()
    label('My delaying strategy    /    The cost of a jump')
    if t<7.15:
        b=Board(1360,515,86,9,tilt=9)
        b.surface_board(showgoals=False,check=1)
        # Possible interruptions to a defensive shuttle.
        b.route('e4 e3',RED,s.a(0,'shuttles',-.46),head=True)
        b.route('e3 e4',RED,s.a(0,'shuttles',-.23),head=True)
        b.pawn('e4',1)
        b.wall('b7h',BLUE,s.a(0,'placing',-.22,.35)*(1-ramp(t,2.38,.29)))
        u=s.a(0,'doubling',-.14,.51)*(1-ramp(t,4.24,.47))
        b.move('e6','e5',0,u)
        headline('A jump can|*save a turn.',104,290,113,INK,GREEN,797)
        for i,(tx,col,delay) in enumerate([('Jump over a pawn',GREEN,.04),('Spend a turn on a wall',RED,1.36),('Or go back a square',RED,2.58)]):
            q=ramp(t,delay,.41)
            y=563+i*105
            text('−1' if i==0 else '+1' if i==1 else '+2',110,y,51,col,'mono',op=q)
            enter(tx,250,y,45,INK,'body',q,640)
        enter('At most one turn saved overall',110,920,43,GREEN,'body',s.a(1,'savings',-.17),840)
        note('The defender chooses the reply. A cooperative opponent could allow more jumps.',110,997,MUTE)
    else:
        label_text='Two walls in reserve'
        cap('9 × 9   /   Defender',960,225,MUTE,30,anchor='c')
        tc(label_text,960,373,108,INK,'main',1680)
        for j in range(2):
            x=609+j*698
            q=ramp(t,7.18+.32*j,.53)
            rect(x-287,468,575*q,57,color(RED,DARK,.3),12)
            rect(x-287,460,575*q,55,RED,12)
            circle(x,485,6,GOLD,q)
        tc('A spare wall lets the defender stay on the same square.',960,664,50,INK,'body',1660)
        enter('To beat walking distance, jump immediately',960,827,67,GREEN,'main',s.a(2,'even',-.32,.45),1740,'c')
        enter('and reduce the distance by two.',960,911,61,GREEN,'italic',s.a(2,'requires',-.17,.47),1700,'c')
        note('With 18 walls placed I proved at least three safe placements remain. A jump alone may still lose.',960,1010,MUTE,1660,'c')

def corridor(s):
    t=s.t;bg(DEEP)
    label('My route test    /    Standard board',109,118,CHALK,MINT)
    # Start wide, push in to see the passage and return for the finish.
    z=ramp(t,1.35,1.53,ease5)*(1-ramp(t,7.4,1.69,ease5))
    c=mix(85,170,z);b=Board(1360,541+348*z,c,9,tilt=9,rot=-3+3*z,dark=True)
    with clip(893,0,1032,1080):
        q=s.a(1,'plugging',-.05,.5)*(1-s.a(2,delay=-.63,d=.43))
        p=s.a(2,'blocking',-.13,.46)*(1-s.a(3,delay=-.43,d=.51))
        b.surface_board(colmap={k:(color(GLOW,PEACH,.93*q),1.) for k in 'e6 e7 e8 e9'.split()})
        for m in position(PASSAGE,9,9)[2]:b.wall(m)
        b.route('e6 e7 e8 e9',GREEN,ramp(t,.32,1.),op=(1-.79*max(q,p)),dots=True)
        for k,v in [('d7h',q),('e8h',p)]:
            if v>0:
                b.wall(k,RED,ghost=True,u=v)
                b.wallx(k,v)
        prog=sat((t-9.85)/2.67)*5
        a=['e6','e7','e8','e9']
        j=min(2,int(prog/2))
        b.move(a[j],a[j+1],0,sat((prog-j*2)/.67))
        if prog<3:b.move('i9','h9',1,sat((prog-1)/.74))
        else:b.move('h9','i9',1,sat((prog-3)/.74))
    headline('Can Orange|*stop Green?',100,309,114,CHALK,MINT,753)
    if t<7.49:
        for i,(tag,code) in enumerate([('No path left','d7h'),('Crosses a wall','e8h')]):
            k=s.a(i+1,delay=-.08)
            y=607+i*127
            cross(140,y-17,33,ORANGE,k,9)
            enter(tag,212,y,54,CHALK,'main',k,626)
        enter('Both blocks are illegal.',110,886,48,ORANGE,'body',s.a(2,'another',-.28),728)
    else:
        enter('3 steps',102,695,148,MINT,'main',s.a(3,'certify',-.29),748)
        enter('12,576 lines checked',111,801,54,CHALK,'body',s.a(3,'routes',-.18),736)
    note('Orange still has ten walls.',111,984,LIGHT)
