"""Engineering and mathematical cutaways for the full-length edit."""
from .board import *

def bits(s):
    t=s.t;bg()
    label('My storage layout    /    7 × 7')
    if t<4.39:
        headline('72 possible|*wall positions',104,316,110,INK,GREEN,818,u=ramp(t,0,.51))
        b=Board(1368,536,107,tilt=9)
        b.surface_board()
        for i in range(36):
            x,y=b.at((i%6+.5,i//6+.5))
            v=ramp(t,.21+i*.028,.37)
            w=ramp(t,1.52+i*.026,.37)
            if v:ln((x-v*33,y),(x+v*33,y),GREEN,12)
            if w:ln((x,y-w*31),(x,y+w*31),RED,10)
            circle(x,y,5,INK,v)
        for j,(h,c,n) in enumerate([(0,GREEN,'36 horizontal'),(1,RED,'36 vertical')]):
            u=ramp(t,.52+1.11*j,.44)
            x,y=144,569+j*102
            ln((x-29*u*(1-h),y-29*u*h),(x+29*u*(1-h),y+29*u*h),c,13,u)
            enter(n,215,y+19,57,c,'body',u,664)
        enter('One yes or no for each.',110,873,56,INK,'main',ramp(t,2.77,.57),811)
        note('These are possible locations. Walls still cannot cross or overlap.',109,993,MUTE,1436)
        return
    tc('Test eight lists together',960,230,87,INK,'main',1644)
    cap('First 64 bits',820,340,MUTE,31,1,1322,'c')
    cap('Last 8',1639,340,AMBER,31,ramp(t,6.1,.37),269,'c')
    for j in range(8):
        y=407+j*56
        stay=j in [2,3,6]
        base=ramp(t,4.37+.101*j,.47)
        fail=ramp(t,5.63+.055*j,.38) if not stay else 0
        more=ramp(t,6.48+j*.12,.51) if stay else 0
        g=(1-.81*fail)*base
        tr(j+1,158,y+13,36,MUTE,'mono',68,g)
        for k in range(72):
            x=207+k*19.7+(96 if k>=64 else 0)
            z=((j+4)*43+(k+1)*29)%47
            if k<64:
                hue=GREEN if z in (0,1,2,3,8) else EDGE
                rect(x-8,y-18,16,36,hue,3,g)
            else:
                hue=AMBER if z in (0,1,2,3,8) else YELLOW
                rect(x-8,y-18,16,36,hue,3,more)
        if not stay:cross(1491,y,18,RED,fail,5)
        else:
            tick(1491,y,18,GREEN,ramp(t,5.78+j*.056,.44),5)
            if j==3:cross(1789,y,18,RED,ramp(t,7.99,.44),5)
            else:tick(1789,y,18,GREEN,ramp(t,7.81+j*.088,.39),5)
    enter('One lookup table shrank from 147.72 to 105.51 MiB.',960,948,52,INK,'body',ramp(t,5.05,.51),1700,'c')
    note('Example lists. Both required and forbidden walls still have to match.',960,1020,MUTE,1720,'c')

OBST='a1h f9 h1h e9 e2 d9 e3 d8 e4 d7 e5 d6 e6 d5 a2h h2h a3h h3h a4h h4h a5h h5h a6h h6h b1v g1v b3v g3v b5v g5v'
def proxy(s):
    t=s.t;bg()
    label('My race test    /    Simplifying the opponent')
    if t<5.82:
        b=Board(1350,525,87,9,tilt=11)
        b.draw(hist=OBST,pieces=False)
        a,o,w=position(OBST,9,9)
        b.pawn(o,1,u=1-ramp(t,.63,.77),op=1-ramp(t,.78,.62))
        b.route('e6 e7 f7 g7 h7 h8 h9',GREEN,ramp(t,1.31,3.54),dots=True)
        for i,wall in enumerate(['d7h','f7h']):
            b.wall(wall,AMBER,ramp(t,2.61+i*1.03,.46))
        b.pawn(a)
        headline('Take away|*one pawn.',103,303,116,INK,RED,784,u=ramp(t,0,.49))
        enter('Orange keeps two walls.',109,641,58,RED,'main',ramp(t,1.63,.47),778)
        enter('Green can still turn.',110,730,50,INK,'body',ramp(t,3.46,.54),762)
        note('One route with two new obstacles. The real game still has both pawns.',111,989,MUTE)
        return
    headline('Could the|*pawns meet?',104,291,109,INK,GREEN,835,u=ramp(t,5.78,.41))
    b=Board(1350,515,108,7,tilt=12)
    b.surface_board()
    b.route('d3 d5',GREEN,ramp(t,6.11,.45),.61,dash=True)
    b.pawn('d3')
    b.move('e4','d4',1,ramp(t,5.91,.73))
    b.jump('d3','d5',GREEN,ramp(t,6.8,.57))
    pulse(*b.at('d4'),64,t-6.57,RED)
    enter('Ignore possible contact',108,553,49,INK,'body',ramp(t,5.95,.49),768)
    enter('7,705',102,765,173,RED,'main',ramp(t,7.6,.59),800)
    enter('wrong winners or times',108,865,48,RED,'body',ramp(t,8.07,.42),778)
    note('Separate test on 741,356 positions. I allowed for contact before accepting a win.',110,1001,MUTE,1678)
def numbers(s):
    t=s.t;bg(DEEP)
    label('Established idea    /    Proof-number search',110,112,CHALK,GOLD)
    if t<5.23:
        tc('Which branch looks cheapest?',960,253,86,CHALK,'main',1652)
        circle(960,377,33,ORANGE)
        for i,(qty,m) in enumerate([(5,0),(1,1),(3,0)]):
            x=417+543*i
            f=ramp(t,.23+.24*i,.69)
            high=ramp(t,2.63,.63)
            tone=color(LIGHT,MINT if m else MUTE,high)
            arrow(bez((960,397),(x,562)),tone,6,f,head=-1)
            circle(x,565,30*f,tone)
            for k in range(qty):
                xx=x+(k-(qty-1)/2)*84
                q=ramp(t,1.08+i*.18+k*.109,.44)
                arrow(bez((x,580),(xx,726)),tone,4,q,head=-1)
                marker('?',xx,730,tone,29,INK,q)
            tc(f'{qty} missing',x,856,53,tone,'body',456,ramp(t,1.9+i*.14,.38))
            if m:
                rect(x-177,488,354,433,MINT,37,high,6)
                enter('Try first',x,982,42,MINT,'mono',ramp(t,3.3,.57),435,'c')
        return
    tc('Both versions took more visits',960,243,80,CHALK,'main',1690)
    # Each triplet is normalized to its ordinary run. The same scale is used across all five groups.
    vals=[(639538,1494152,1392296),(442758,1231998,1160252),(86816,141839,122193),(699658,1342127,1429405),(302420,548225,451721)]
    for j,(tx,col) in enumerate([('Usual search',LIGHT),('Trial A',ORANGE),('Trial B',GOLD)]):
        x=[428,879,1268][j]
        rect(x,314,29,29,col,5)
        text(tx,x+48,343,39,CHALK,'body')
    for i,vs in enumerate(vals):
        x=322+318*i
        for j,v in enumerate(vs):
            h=154*v/vs[0]*ramp(t,5.24+i*.126+j*.23,.49)
            rect(x-111+j*79,850-h,65,h,[LIGHT,ORANGE,GOLD][j],5)
        tc('Test '+str(i+1),x,932,42,CHALK,'body',276)
    ln((136,851),(1780,851),LIGHT,3)
    note('Bar heights compare visits with the usual search in each test.',960,1010,LIGHT,1638,'c')
def horizon(s):
    t=s.t;bg()
    label('Standard 9 × 9    /    If a forced win exists')
    if t<6.65:
        tc('How long could it take?',960,244,94,INK,'main',1679)
        a='e2 e8 e3 e7'
        b=' d3 d7 e3 e7'
        for i,x in enumerate((429,1491)):
            q=ramp(t,.06+i*1.36,.54)
            with alpha(q):
                bo=Board(x,565,52,9,tilt=10)
                bo.replay(a+(b if i else ''),4+(sat((t-1.42)/3.08)*4 if i else 0))
                tc(['Start','Back at the start'][i],x,906,44,INK,'body',585,1 if not i else ramp(t,3.96,.41))
        arrow([(716,574),(1205,574)],MUTE,8,ramp(t,1.08,1.44),1,head=23)
        enter('4 turns',960,503,55,INK,'main',ramp(t,1.34,.5),421,'c')
        cross(957,580,80,RED,ramp(t,4.29,.49),12)
        enter('Time wasted',959,728,54,RED,'italic',ramp(t,4.86,.52),438,'c')
        note('A fastest win against maximum delay cannot revisit exactly the same position.',960,1006,MUTE,1731,'c')
        return
    tc('An upper limit on the length of a win',960,219,75,INK,'main',1702)
    for i,(tx,val,c) in enumerate([('1GeV’s formal proof',215082,MUTE),('My refinement',139893,GREEN)]):
        q=ramp(t,6.58+1.19*i,.76)
        y=349+162*i
        text(tx,162,y,46,INK,'body',op=q)
        tr(f'{val:,} turns',1754,y,57,c,'main',720,q)
        meter(164,y+29,1588,47,q*val/215082,c)
    # A schematic path to the same later position, with a shortcut if the winning wall was already usable.
    u=ramp(t,8.51,.59)
    for j in range(6):
        x=288+268*j
        f=ramp(t,8.36+.094*j,.38)
        if j:ln((x-268,749),(x,749),MUTE,5,f)
        circle(x,749,16 if 0<j<5 else 26,INK if j in (0,5) else MUTE,f)
        if j==2:rect(x-43,737,86,24,AMBER,6,f)
    edge=[(288+u*1340,764+120*sin(pi*u)) for u in np.linspace(0,1,80)]
    v=ramp(t,9.23,1.53)
    arrow(edge,GREEN,7,v,1,head=21)
    rect(915,872,86,24,AMBER,6,ramp(t,9.81,.49))
    enter('Same wall, same result, sooner',960,961,43,GREEN,'main',ramp(t,10.22,.47),1595,'c')
    note('My argument uses arithmetic checked in Python. It has not been formalized in Lean.',960,1022,MUTE,1746,'c',u)
