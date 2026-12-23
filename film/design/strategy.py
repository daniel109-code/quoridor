from .board import *

def fence(s):
    t=s.t;bg()
    label('My move ordering    /    Preventing a threat')
    b=Board(1350,515,106,7,tilt=9,labels=True)
    a,o,w=position(FENCE)
    first=s.a(1,'horizontal',-.41,.61)*(1-s.a(2,delay=-.23,d=.51))
    safe=s.a(2,'build',-.13,.56)
    test=s.a(2,'dangerous',-.37,.52)*(1-s.a(3,delay=-.38,d=.49))
    steep=ramp(t,4.58,1.32)*(1-ramp(t,6.85,.54))
    short=s.a(1,'three',-.55,.66)*(1-first)
    b.draw(a=a,b=o,walls=w,pieces=False)
    b.route('e3 f3 f2 f1',RED,short,dots=True,sw=.102)
    b.route(shortest(7,7,w+('f2h',),o,1),RED,steep,dots=True,sw=.082)
    b.wall('f2h',RED,first)
    b.wall('f2v',BLUE,safe)
    if test>0:
        b.wall('f2h',RED,ghost=True,u=test)
        b.wallx('f2h',test)
    b.pawns(a,o)
    headline('A wall that|*blocks a wall',104,288,111,INK,RED,807,u=ramp(t,0,.54),gap=.98)
    if t<7.7:
        enter('Walking distance for Orange',112,564,46,MUTE,'body',s.a(1,delay=-.35),776)
        enter('3',107,841,252,GREEN,'main',s.a(1,'three',-.24),273)
        if first:
            arrow([(313,753),(462,753)],INK,12,first,first)
            enter('12',538,841,238,RED,'main',first,352)
        if t>=6.84:enter('Rewind',112,925,51,RED,'italic',s.a(2,delay=-.21,d=.26),774)
    else:
        enter('Build vertically first.',108,577,62,BLUE,'main',safe,792)
        enter('The two walls would cross.',110,672,46,INK,'body',s.a(2,'now',-.21),755)
        enter('3 steps',104,877,128,GREEN,'italic',s.a(3,delay=-.19),731)
    note('7 × 7    /    Five walls each at the start',110,993,MUTE)
def tactics(s):
    t=s.t;bg(DEEP)
    label('My move ordering    /    Three ideas to try',109,109,CHALK,GOLD)
    tc('What else could work?',960,255,92,CHALK,'main',1660)
    for i,(tag,desc,hist) in enumerate([('Preempt','Prevent a threat','d6h c5h b6h d4v'),('Prepare','Set up the next wall','c6v d1h e2v'),('Race','Try moving instead','d6h d5h b6h c6v f4h d4v f2h d2v e3h f1h')]):
        x=363+i*597
        v=ramp(t,[.01,4.33,7.02][i],.59)
        tone=.17+.83*v
        with alpha(tone):
            b=Board(x,563+18*(1-v),61,7,tilt=12,dark=True)
            a,o,w=position(hist)
            b.draw(walls=w)
            if i==0:
                u=ramp(t,.72,.44)*(1-ramp(t,2.16,.54))
                # e6v prevents a possible e6h, among its conflicts.
                b.wall('e5v',AMBER,ghost=True,u=u)
                b.wall('e6v',BLUE,s.a(0,'preventing',-.33,.62))
                b.pawns(a,o)
            elif i==1:
                b.wall('b1h',AMBER,s.a(1,'setups',-.42,.48))
                b.pawns(a,o)
            else:
                q=s.u(2,'raced',-.32,.56)
                if t<9.43:
                    b.wall('e5v',AMBER,ghost=True,u=s.a(2,'wall',-.47,.33)*(1-s.a(2,'stepped',-.09,.4)))
                    b.move(a,'c1',0,s.u(2,'stepped',-.04,.47)*(1-ramp(t,9.12,.28)))
                else:
                    b.route('d1 d2',GREEN,s.a(2,'or',-.29,.38))
                    b.move(a,'d2',0,q)
                b.pawn(o,1)
            tc(tag,x,883,64,GOLD,'italic',520)
            tc(desc,x,952,42,CHALK,'body',529)
    # A suggestion is verified only after the exhaustive reply check.
    if t>7.78:note('The search still had to answer every legal reply.',960,1031,LIGHT,1640,'c',s.a(2,'saved',-.1))
def visits(title,heading,rows,top,maxval,delta,du,suffix=' visits',unit='Search visits',dark=False):
    fg=CHALK if dark else INK
    rest=MID if dark else PALE
    label(title,108,113,fg,MINT if dark else GREEN)
    tc(heading,960,270,95,fg,'main',1730)
    for i,(tag,v,x,col) in enumerate(rows):
        y=top+i*177
        enter(tag,161,y,46,fg,'body',sat(x*3),800)
        if x>0:tr(f'{round(x*v):,}'+suffix,1753,y,50,col,'mono',820,sat(x*3))
        meter(162,y+29,1593,57,v/maxval*x,col,rest,6)
    if delta:enter(delta,960,900,77,MINT if dark else GREEN,'italic',du,1676,'c')
def votes(s):
    t=s.t;bg()
    if t<5.96:
        label('My weighting rule    /    Move ordering')
        tc('Which example gets a bigger vote?',960,238,85,INK,'main',1680)
        for i,k in enumerate(['a2h','d3h']):
            x=520+883*i
            b=Board(x,561,64,tilt=9)
            b.draw(hist='',pieces=False)
            b.route('d1 d7',GREEN,ramp(t,.08,.82),dash=True)
            b.pawns('d1','d7')
            v=ramp(t,1.64+2.17*i,.5)
            b.wall(k,BLUE,v)
            enter(['Distant wall','Across the path'][i],x,887,46,INK,'body',v,710,'c')
            enter(['4 votes','1 vote'][i],x,992,71,[GREEN,RED][i],'italic',v,727,'c')
        ln((960,315),(960,988),EDGE,2)
    else:
        visits('My test    /    7 × 7 with four walls each','What voting saved',[
            ('Without voting',56207523,s.a(1,'one',-.55,.94),MUTE),
            ('With voting',41838901,s.a(1,'to',-.27,.87),GREEN)],410,56207523,'25.6% fewer visits',s.a(1,'forty',-.12,.62))
        note('The same hints and memory limits. Both proofs passed the checker.',960,998,MUTE,1620,'c',s.a(2,delay=-.22))
def trials(s):
    t=s.t;bg()
    label('My search trials    /    Scouting moves')
    if t<3.51:
        b=Board(1368,520,104,tilt=13,rot=3)
        b.draw(hist='d2 d6')
        b.aim('d6',RED,s.a(0,'still',-.26),1.2)
        b.route('d2 d3 d4 d5',GREEN,s.a(0,'pawn',-.29,.64))
        b.pawn('d2',0)
        for i,k in enumerate(['d4h','b4h','d3v']):
            b.wall(k,AMBER,ghost=True,u=ramp(t,1.36+i*.51,.42))
        headline('Simplify the|*race first.',104,330,113,INK,GREEN,798)
        enter('Hold one pawn still.',112,651,55,RED,'main',s.a(0,'still',-.55),750)
        enter('Rank possible obstacles.',112,743,49,INK,'body',s.a(0,'scout',-.31),739)
        note('An estimate to guide the search.',110,993,MUTE)
    elif t<10.02:
        tc('Give many moves a short trial',960,267,95,INK,'main',1660)
        for j,(count,label0) in enumerate([(8,'8 replies'),(17,'17 replies'),(32,'Every reply')]):
            x=400+559*j
            v=ramp(t,[4.27,5.91,7.41][j],.87)
            for i in range(32):
                u=sat((v*34-i)/3)
                rect(x-197+50*(i%8),433+58*(i//8),39,40,PALE,4)
                if i<count:
                    rect(x-197+50*(i%8),433+58*(i//8),39*u,40*u,GREEN if j==2 else BLUE,4)
            enter(label0,x,749,61,GREEN if j==2 else INK,'main',v,521,'c')
            if j<2:arrow([(x+222,538),(x+307,538)],MUTE,6,v,v)
            ll=['Many candidates','Promising moves','Finalists'][j]
            cap(ll,x,378,MUTE,24,op=v,anchor='c')
        enter('Only a complete check can prove a candidate works.',960,949,48,GREEN,'body',s.a(2,delay=-2,d=.73),1690,'c')
        note('Illustration with 32 legal replies.',960,1010,MUTE,1650,'c')
    else:
        tc('Share answers across searches',960,269,88,INK,'main',1640)
        for i in range(9):
            x=280+i*170
            v=ramp(t,10.05+.07*i,.48)
            with alpha(v):Board(x,457,22,5,tilt=9).draw(a='c1',b='c5',walls=['a1h','c2v','b3h'][i%3])
            if v:arrow(bez((x,540),(960,660)),GREEN,4,v,.76,head=-1)
        rect(581,644,758,104,INK,9)
        tc('Shared answers + hints',960,712,50,CHALK,'body')
        enter('215 MB of hints became 45 KB',960,884,77,GREEN,'main',s.a(2,'saved',-.44,.69),1622,'c')
        note('48-position test. Keep only the hints used in replay, then compress.',960,996,MUTE,1720,'c',s.a(2,'saved',-.54))
def chain(s):
    t=s.t;bg(DEEP)
    if t<8.48:
        label('My move ordering    /    7 × 7, ten walls each',108,116,CHALK,MINT)
        headline('Extend the|*barrier.',103,338,126,CHALK,MINT,786)
        b=Board(1378,567,102,7,tilt=8,labels=True,dark=True)
        b.draw(hist='d6h f1h b6h c1v',pieces=False)
        q=s.a(0,'extend',-.13,.63)
        b.route('d7 e7 f7 f6 e6 e1',RED,ramp(t,.1,1.4),op=1-.86*q,dash=True,sw=.064)
        b.route('d7 c7 b7 a7 a6 a5 a4 a3 a2 a1',RED,ramp(t,.89,1.6),dots=True)
        b.pawns('d1','d7')
        b.wall('f6h',AMBER,q)
        if q:cross(*b.at((5,5.5)),22,RED,q)
        pulse(*b.pair('f6h'),94,t-3.18,GOLD)
        enter('Still 9 steps',109,687,78,CHALK,'main',s.a(1,'route',-.31),777)
        enter('One fewer way out.',112,798,56,GOLD,'body',s.a(1,'but',-.17),784)
        note('The extension worked against 56 of 64 replies in this proof.',110,989,LIGHT,891,op=s.a(1,'but',-.69))
    else:
        visits('My test    /    After d6h and f1h','One branch, same result',[
            ('Earlier move hints',89979558,s.a(2,delay=-.16,d=1.17),LIGHT),
            ('With the extension',2980653,s.a(2,'ten' if 'ten' in s.rows[2]['text'] else 'ninety',-.36,.73),MINT)],410,89979558,'96.7% fewer visits',s.a(2,'to',-.14,.54),dark=True)
        note('Both proofs deny Orange a forced win by turn 36 on this branch.',960,996,LIGHT,1680,'c')
def failures(s):
    t=s.t;bg()
    if t<6.57:
        visits('My benchmarks    /    Five three-wall tests','Sometimes, a shortcut costs more',[
            ('Usual move order',2225146,ramp(t,.45,1.24),MUTE),
            ('Previously successful walls first',4471440,ramp(t,2.25,2.08),RED)],410,4471440,'',0)
        enter('About twice as many visits',960,889,78,RED,'italic',s.a(0,'doubled',-.3),1676,'c')
        note('A different wall can yield a proof that applies to many more boards.',960,997,MUTE,1560,'c')
    else:
        label('My benchmarks    /    Ranking by reuse')
        tc('Fewer visits, more time',960,290,105,INK,'main',1660)
        for i,(tag,a,b) in enumerate([('Simple order','2.23 million','3.42 s'),('Rank by reuse','2.02 million','4.30 s')]):
            x=514+i*892
            tc(tag,x,465,52,MUTE,'body')
            q=ramp(t,7.04+.56*i,.62)
            enter(a,x,643,94,GREEN if i else INK,'main',q,793,'c')
            cap('visits',x,707,MUTE,25,op=q,anchor='c')
            u=ramp(t,8.85+.61*i,.52)
            enter(b,x,868,98,RED if i else INK,'main',u,742,'c')
            cap('CPU time',x,927,MUTE,25,op=u,anchor='c')
        ln((960,390),(960,934),EDGE,2)
        note('I also tested learned scores. They could guide the order, never settle a game.',960,1010,MUTE,1720,'c')
def check(s):
    t=s.t;bg()
    label('Independent checking    /    My implementation')
    if t<7.53:
        headline('Can we trust|*a shortcut?',102,316,110,INK,GREEN,806)
        for j,(word,cue) in enumerate([('Rebuild legal moves',3.31),('Check the paths and supplies',4.01),('Account for every reply',5.56)]):
            y=605+j*105;v=ramp(t,cue,.6)
            enter(word,201,y,44,INK,'body',v,708)
            tick(136,y-11,28,GREEN,v)
        x=1398;y=520
        circle(x,y,305,PALE,1.,34)
        for k in range(20):
            a=k*tau/20-pi*.5
            v=ramp(t,.10+.067*k,.53)
            u=ramp(t,2.49+.182*k,.44)
            xx=x+305*cos(a);yy=y+305*sin(a)
            if v:
                ln((x,y),(xx,yy),color(EDGE,GREEN,u),3,.54*u)
                circle(xx,yy,37*spring(v),color(INK,GREEN,u))
                tick(xx,yy,20,CHALK,u)
        circle(x,y,142,INK)
        inum=sum(ramp(t,2.49+.182*k,.44)>.91 for k in range(20))
        tc(f'{inum}/20',x,y+21,69,CHALK,'main',222)
        cap('Example replies',x,937,MUTE,25,anchor='c')
        note('A separate checker can reject a proposed strategy.',110,990,MUTE)
    else:
        tc('Send the proof as it is built',960,267,100,INK,'main',1685)
        for j,word in enumerate(['Search','Hold briefly','Check']):
            x=289+j*671
            cap(word,x,402,MUTE,31,anchor='c')
        for k in range(7):
            x=184+k*227;y=595
            if k<6:arrow([(x+76,y),(x+147,y)],MUTE,5)
            u=ramp(t,7.58+k*.27,.43)
            rect(x-66,y-98,132,195,PALE,7)
            abandoned=k in [2,4]
            v=ramp(t,11.23+(k-2)*.34,.83) if abandoned else 0
            c=RED if abandoned else GREEN if k>4 else INK
            with alpha(u*(1-v)):
                with trans(0,142*v):
                    rect(x-66,y-98,132,195,c,8)
                    for i in range(5):ln((x-39,y-56+i*24),(x+29-21*(i%2),y-56+i*24),CHALK,5,.9)
                    if k>4:tick(x,y+62,23,CHALK,ramp(t,9.41+.34*(k-5),.44))
            if v:cross(x,y,26,RED,v)
        q=ramp(t,9.17,.73)*(1-ramp(t,11.48,.46))
        enter('Recycle a record’s slot after its last use.',960,891,57,INK,'body',q,1670,'c')
        enter('Skip unused branches. Keep every claim the proof needs.',960,882,51,GREEN,'body',s.a(2,'abandoned',-.65),1660,'c')
        note('Larger proof streams could be checked without storing the entire file.',960,996,MUTE,1640,'c')
