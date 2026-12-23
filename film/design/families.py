from .board import *

def reason(s):
    t=s.t;bg(DEEP)
    label('My approach    /    Reusing proofs',108,116,CHALK,MINT)
    # Pull from a macro view of one edge to the entire board.
    pan=ease5(ramp(t,5.86,2.52,lambda x: sat(x)))
    b=Board(1413-35*pan,553+11*pan-(1.55*(203-100*pan))*(1-pan),203-100*pan,tilt=9+11*pan,rot=-2-4*pan,dark=True)
    with clip(930,0,990,1080):
        b.surface_board(colmap={'d3':GLOW})
        b.route('d2 d3',GREEN,s.a(0,"changed",-.2,.65),sw=.095)
        for i,k in enumerate(['c2h','d2h']):
            u=ramp(t,4.87+.90*i,.26)*(1-ramp(t,5.58+.93*i,.21))
            if u>0:b.wall(k,RED,ghost=True,u=u)
        extra=ramp(t,7.36,.71)
        b.wall('a5h',AMBER,extra)
        b.pawns('d2','d6')
        if extra>0:pulse(*b.pair('a5h'),110,t-7.92,AMBER)
    headline('What has to|*stay true?',104,349,126,CHALK,MINT,756,u=ramp(t,0,.62))
    cap('One step    /    d2 to d3',113,616,LIGHT,28,op=s.a(0,'what',-.31))
    for j,k in enumerate(['c2h','d2h']):
        q=ramp(t,4.94+.9*j,.43)
        x=113+342*j
        cross(x+27,750,31,ORANGE,q,10)
        enter(k,x+99,777,81,CHALK,'mono',q,207)
    enter('Could a distant wall change the ending?',111,935,41,CHALK,'body',s.a(2,'ignore',-.41),757)
def lists(s):
    t=s.t;bg()
    label('My proof rules    /    Wall conditions')
    if t<8.5:
        b=Board(1334,495,102,tilt=8,labels=True)
        b.surface_board(colmap={'c5':(GLOW,s.a(0,'force',-.72))})
        b.wall('d5h',BLUE,s.a(0,'must',-.14,.54))
        b.route('d4 d5 c5',GREEN,s.a(0,'force',-.3,1.),sw=.094)
        b.pawns('d4','d5')
        headline('One sideways|*jump',105,283,103,INK,GREEN,781)
        v=s.a(0,'walls',-.18)
        ln((112,536),(214,536),BLUE,16,v)
        enter('Must be there',252,550,48,INK,'body',v,635)
        enter('d5h blocks the straight jump.',110,635,42,BLUE,'body',v,758)
        p=s.a(1)
        ln((112,752),(214,752),RED,14,p,[12,21])
        enter('Must stay open',252,766,48,INK,'body',p,635)
        enter('Both edges of Green’s jump',110,850,42,RED,'body',p,762)
        for i,k in enumerate(('c4h','d4h','c5v','c4v')):
            v0=ramp(t,5.47+i*.71,.26)*(1-ramp(t,6.12+i*.71,.18))
            if v0>0:b.wall(k,RED,ghost=True,u=v0)
        note('Dashed walls show possible obstructions, one at a time.',110,992,MUTE)
    else:
        tc('Keep just the conditions that matter',960,254,86,INK,'main',1680)
        cap('Example',112,346,MUTE,24)
        for j,name0 in enumerate(['Reply A','Reply B','Reply C','Combined']):
            y=426+137*j;v=ramp(t,8.52+.55*j,.43)
            tr(name0,457,y+12,44,INK,'body',op=v)
            for k in range(9):
                x=591+k*130
                raw=([0,2,4,8],[0,1,6],[1,2,3,7])[j] if j<3 else [0,1,2,3,4,6,7,8]
                v1=ramp(t,11.44+(k%4)*.26,.52) if j==3 and k in [3,6,7] else 0
                rect(x-51,y-45,102,90,PALE,8,v)
                if k in raw:
                    col=BLUE if k in (0,4) else RED
                    ln((x-32,y),(x+32,y),col,13,v*(1-v1),[10,18] if col==RED else 0)
                    if v1:tick(x,y,25,GREEN,v1)
            if j==3:ln((176,765),(1744,765),EDGE,2,v)
        enter('Drop a condition only if every necessary move still works.',960,986,42,GREEN,'body',s.a(2,'tested',-.46),1690,'c')

def reuse(s):
    t=s.t;bg()
    label('My proof rules    /    Sharing')
    if t<7.15:
        tc('One proof, many positions',960,253,97,INK,'main',1670)
        for j in range(5):
            x=245+j*358
            u=ramp(t,.08+j*.36,.55)
            with trans(x,539+48*(1-u),.8+.2*u),alpha(u):
                b=Board(0,0,44)
                b.draw(walls=['','a5h','e2v','e4h a5v','d5v b1v'][j])
                b.route('d2 d3',GREEN,s.a(0,'cover',-.3+j*.11,.45))
                b.pawn('d2',0)
                b.move('d6',['d6','e6','c6','d6','d7'][j],1,s.u(0,'enemy',-.32+j*.11,.59))
                if j in [1,3]:
                    b.aim(['d6','e6','c6','d6','d7'][j],RED,s.a(0,'locations'),1.24)
            if u>0:
                ln((x,733),(x,788),GREEN,3,u)
                ln((x-10,788),(x+10,788),GREEN,3,u)
            tick(x,828,24,GREEN,s.a(0,'supplies',-.26+.12*j,.4))
        enter('Check the next player, supplies and time on every board.',960,963,45,GREEN,'body',s.a(0,'if',-.25),1650,'c')
    else:
        headline('Is the old path|*still open?',99,313,107,INK,GREEN,790)
        b=Board(1378,515,100,tilt=16,rot=1.5)
        b.surface_board()
        b.route('d2 d3 d4 d5 d6 d7',GREEN,s.a(1,"reused",-.1,1.),dots=True)
        b.wall('a5h',BLUE,s.a(1,"too",-.27))
        b.wall('e3v',BLUE,s.a(1,"doors",-.18))
        b.pawns('d2','f6')
        enter('5 steps',107,687,126,GREEN,'main',s.a(1,'shortest',-.48),684)
        enter('No need to measure it again.',111,812,46,INK,'body',s.a(1,'doors',-.09),750)
        note('This holds while the pawn stays put and the previous route remains open.',110,990,MUTE)

def hidden(s):
    t=s.t;bg(DEEP)
    label('My proof rules    /    Leaving a wall unnamed',108,109,CHALK,MINT)
    enter('60 possible walls',102,299,98,CHALK,'main',ramp(t,0,.48),826)
    # An illustration of the accounting step, not a particular opening.
    for i,(word,cue) in enumerate([('Spend one wall',3.04),('Use one turn',3.83),('Keep the location open',5.04),('Find one response',6.39)]):
        y=470+i*107
        u=ramp(t,cue-.33,.51)
        if i<2:marker('−',148,y-20,MINT,31,INK,u)
        elif i==2:marker('?',148,y-20,GOLD,31,INK,u)
        else:tick(148,y-21,35,MINT,u,9)
        enter(word,215,y,50,CHALK,'body',u,664)
    gs=s.a(2,'fifty',-.23,1.66)
    for i in range(60):
        j=i%10;k=i//10
        x=995+83*j
        y=312+76*k+(49*gs if k==5 else 0)
        q=sat((gs*61-i)*.15) if i<50 else s.a(2,'ten',-.3,.59)
        co=color(LIGHT,MINT if i<50 else GOLD,q)
        v=ramp(t,.27+i*.019,.36)
        if v>0:
            with trans(x,y,1,90*(1-ramp(t,5.1+i*.014,.46))*(i%2)):
                rect(-25*v,-10,50*v,20,co,5,v)
                circle(0,0,3,DEEP,v)
    enter('50 covered',1370,223,56,MINT,'main',s.a(2,'fifty',-.15),746,'c')
    enter('10 to investigate',1370,866,56,GOLD,'main',s.a(2,'ten',-.15),795,'c')
    note('Illustration only. In the actual game every wall has a location from the moment it is played.',109,993,LIGHT)

def detour(s):
    t=s.t;bg()
    label('My proof rules    /    Detours')
    if t<4.44:
        headline('Split off only|*the exceptions.',103,337,107,INK,GREEN,806)
        for i in range(3):
            x=205+i*193;q=ramp(t,.28+i*.38,.41)
            with trans(x,701,1,i*4-4):
                rect(-65,-116,130,236,INK,13,q)
                tc('?',0,32,97,GOLD,'main',op=q)
        v=s.a(0,'splitting',-.32,1.21)
        for i,desc in enumerate(['The plan still works','Check separately']):
            col=[GREEN,RED][i]
            arrow(bez((960,523),(1190,337+384*i)),col,8,v,v)
            enter(desc,1238,351+384*i,50,col,'main',v,583)
        if v:circle(959,523,36,INK,v)
        note('I can also look back at earlier proofs and recheck whether their conditions still fit.',111,975,MUTE,1700,op=v)
    else:
        headline('Two routes.|*One unknown.',101,335,106,INK,GREEN,772)
        b=Board(1363,515,105,tilt=13,rot=3-4*s.p)
        b.surface_board()
        u=ramp(t,4.55,.86)
        v=ramp(t,4.91,.86)
        shared=ramp(t,8.72,.44)
        side=ramp(t,6.1,.41)*(1-ramp(t,8.01,.36))
        b.route('d1 d2 c2 c7',GREEN,u,1-.56*side-.55*shared,dots=True)
        b.route('d1 d2 e2 e7',BLUE,v,1-.55*shared,dots=True)
        b.pawns('d1','f6')
        b.wall('b4h',RED,ghost=True,u=side)
        b.wall('d1h',RED,ghost=True,u=shared)
        if side:cross(*b.at((2,3.5)),24,RED,side)
        if shared:cross(*b.at((3,.5)),24,RED,shared)
        if t<8.6:
            enter('One route is cut.',111,648,55,RED,'main',side,775)
            enter('The other still works.',111,757,55,BLUE,'main',side,775)
        else:
            enter('Both use this edge.',111,648,55,RED,'main',shared,775)
            enter('Check this wall separately.',111,753,49,INK,'body',shared,785)
        note('Losing both chosen routes does not rule out a different path.',110,988,MUTE,1720,op=shared)
def swap(s):
    t=s.t;bg()
    label('My exchange checks    /    Changing the move order')
    bad=t>=8.74
    v=s.a(2,'slide',-.1,.77) if bad else 0
    # The endings below are legal histories from the report, or a proposed illegal order.
    title='Can the walls trade places?' if not bad else 'What if the wall shifts?'
    tc(title,960,230,88,INK,'main',1690)
    for i,x in enumerate((473,1447)):
        b=Board(x,565,77,labels=False,tilt=6)
        b.surface_board()
        if not bad:
            turn=3*sat((t-1.42)/3.72)
            old=['a3v','a6h'][i]
            later=['a6h','a3v'][i]
            b.wall(old,BLUE if not i else AMBER,sat(turn/.45))
            b.wall(later,AMBER if not i else BLUE,sat((turn-2)/.48))
            b.pawn('d1',0)
            b.move('d7','d6',1,sat((turn-1)/.49))
        else:
            u=ramp(t,8.69,.45)
            if i==0:
                b.wall('a3v',BLUE)
                b.pawns('d1','d6')
            else:
                b.wall('a3v',BLUE,1-u)
                b.move('d6','d7',1,u)
                b.pawn('d1')
            with trans(b.c*v*2,0):b.wall('a6h',AMBER)
            if i==1:
                b.route('d7 d6',RED,s.a(2,'order',-.42),dash=True)
                b.pawn('d7',1)
                cross(*b.at((3,5.5)),26,RED,s.a(2,'blocks',-.26,.32),9)
        tag='a6h' if v<.5 else 'c6h'
        seq=['a3v','d6',tag][::1-2*i]
        for j,k in enumerate(seq):
            col=BLUE if k=='a3v' else AMBER if k==tag else INK
            if bad and i and j>0:col=RED if j==1 else EDGE
            tc(k,x+(j-1)*164,942,52,col,'mono')
    if not bad:
        u=s.a(1,'identical',-.31)
        enter('=',960,612,153,GREEN,'main',u,210,'c')
        enter('Same state',960,716,40,GREEN,'body',u,300,'c')
        note('The same player moves next, with the same walls and time left.',960,1023,MUTE,1610,'c',s.a(1))
    else:
        u=s.a(2,'blocks',-.35)
        cross(960,559,71,RED,u)
        enter('Blocked',960,706,43,RED,'body',u,306,'c')
        note('On the right the wall blocks the step from d7 to d6.',960,1023,RED,1520,'c',u)
