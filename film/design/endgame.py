"""Pay off the two choices, then separate proofs, lower bounds and a draft."""
from .board import *
import csv
LAP=' d3 d5 c3 e5'
LATE='c1 d6 b1 d5 a1 d4 a2 d3 a3 d2 c1h'
@lru_cache(maxsize=1)
def line42():
    moves=' '.join(' '.join(r.split()[1:]) for r in Path('../lines/7-7-4.moves').read_text().splitlines()[1:])
    assert len(moves.split())==42
    return moves

def trim(s):
    t=s.t
    if t<5.12:
        bg()
        label('My test    /    The opening puzzle')
        tc('What reached the checker?',960,279,90,INK)
        for j,(n,name0,tone) in enumerate([(4945235,'Send immediately',MUTE),(2306058,'Hold briefly',GREEN)]):
            y=426+j*204
            f=ramp(t,[.21,2.4][j],1.61,smooth)
            text(name0,176,y,45,INK,'body')
            tr(f'{round(n*f):,} records',1744,y,48,tone,'mono')
            meter(177,y+30,1567,72,f*n/4945235,tone)
        enter('53% fewer records',960,895,83,GREEN,'italic',ramp(t,3.83,.55),1460,'c')
        note('Both runs made 21,602,709 visits. Combined CPU time fell from 37.59 to 34.49 seconds.',960,998,MUTE,1640,'c')
        return
    bg(DEEP)
    u=ramp(t,6.45,1.34,ease5);solid=ramp(t,7.23,.57)
    circgrid(1362,533,440,CHALK,t,.085)
    b=Board(1362,531,105+u*5,rot=-13*(1-u),tilt=28-18*u,dark=True)
    label('The opening puzzle' if t<7.2 else 'The opening puzzle    /    Choice B',113,123,CHALK,ORANGE)
    if t<7.2:
        headline('Which move|*wins?',103,360,144,CHALK,ORANGE,757)
        for j,q in enumerate(['Step forward','Build behind you']):
            v=1-(u if j==0 else 0)
            marker('AB'[j],142,666+j*108,TANGERINE if j==0 else GOLD,34,INK,v)
            text(q,203,684+j*108,58,CHALK,'body',op=v)
    else:
        headline('The wall|*behind you.',105,310,126,CHALK,GOLD,772,u=ramp(t,7.15,.42))
        if t<11.38:
            enter('Two fewer ways in',109,640,61,MINT,'main',ramp(t,8.94,.56),778)
            enter('Green has to go around.',112,739,44,CHALK,'body',ramp(t,9.95,.58),763)
        else:
            enter('Orange wins by turn 60',109,588,64,ORANGE,'main',ramp(t,11.38,.47),792)
            z=ramp(t,11.89,3.28)
            for i in range(69):
                x,y=120+i%23*31.7,666+(i//23)*35
                h=ramp(z*70,i,1.45)
                rect(x-12,y-12,24,24,MID,4)
                rect(x-12*h,y-12*h,24*h,24*h,MINT,4)
            text(f'{min(69,round(z*69)):2d} / 69 replies checked',110,848,46,CHALK,'mono',mw=773)
            tick(789,835,35,MINT,ramp(t,15.10,.44))
    b.draw(hist=PUZZLE,colmap={'d4':(PEACH,1-u)},pieces=False)
    b.route('d5 d4',RED,1-u,sw=.106)
    b.wall('d6h',AMBER,ghost=True,u=1-solid)
    b.wall('d6h',AMBER,u=solid)
    b.pawns('d3','d5')
    for j,q in enumerate(['d','e']):
        f=ramp(t,8.75+.53*j,.52)
        if f<=0:continue
        x,y=b.at(q+'7')
        b.route([q+'6',q+'7'],GREEN,f,.8,dash=True,sw=.072)
        circle(x,y+53,23,RED,f)
        cross(x,y+53,14,CHALK,f,5)
    pulse(*b.pair('d6h'),84,t-7.49,GOLD)
    note('7 × 7     /     Five walls each at the start',110,968,LIGHT)
def looping_board(t):
    step=sat(t/4.92)*8
    b=Board(1350,514,107,tilt=9,labels=True)
    b.replay(DRAW+LAP*2,17+step,.78)
    cap('One possible continuation',1346,1007,MUTE,27,1,878,'c')
    for i,(q,co) in enumerate(zip(['d3','d5','c3','e5'],[RED,GREEN]*2)):
        x=185+i*179
        f=sat(step-i) if step<4 else sat(step-4-i)
        light=(int(step)%4==i and step<8)
        rect(x-70,622,140,130,co if light else PALE,19)
        tc(q,x,709,63,CHALK if light else INK,'mono')
        ln((x-52,779),(x-52+104*f,779),co,9)
    arrow([(722,824),(722,871),(183,871),(183,824)],MUTE,5,ramp(t,1.6,.79),1,head=18)
def reveal(s):
    t=s.t;bg()
    if t>=6.8:
        label('The opening puzzle    /    One example')
        headline('Ten moves|*later',104,314,119,INK,GREEN,798)
        looping_board(t-6.8)
        return
    label('The opening puzzle    /    Choice A')
    headline('Walk|*forward.',104,294,118,INK,RED,807,u=ramp(t,0,.4))
    b=Board(1350,514,107,tilt=9,labels=True)
    b.draw(hist=PUZZLE,pieces=False)
    v=ramp(t,.12,.76);u=ramp(t,5.1,.78)
    b.move('d5','d4',1,v)
    b.aim('d5',GREEN,ramp(t,4.52,.62))
    b.jump('d3','d5',GREEN,ramp(t,4.73,.46),1-.4*u,-1)
    b.move('d3','d5',0,u,True)
    pulse(*b.at('d5'),65,t-5.67,GREEN)
    enter('Green has 73 choices',110,543,52,INK,'body',ramp(t,1.36,.52),751)
    for i in range(73):
        x,y=126+i%15*46,618+(i//15)*43
        v=ramp(t,1.6+i*.021,.25)
        q=ramp(t,3.62+i*.011,.33) if i<72 else ramp(t,4.95,.4)
        if i<72:rect(x-17*v,y-17*v,34*v,34*v,color(EDGE,RED,q),6)
        else:
            circle(x,y,17*v,color(EDGE,GREEN,q))
            tick(x,y,12,CHALK,q,3.7)
            pulse(x,y,32,t-5.16,GREEN)
    enter('72 lose',107,924,79,RED,'main',ramp(t,3.69,.55),314)
    enter('1 draws',485,924,79,GREEN,'italic',ramp(t,5.2,.62),380)
def loop(s):
    t=s.t;bg()
    label('My checker    /    Proving a draw')
    if t<3.41:
        headline('What if they|*break out?',104,312,110,INK,RED,801,u=ramp(t,0,.36))
        looping_board(9+8/30-6.8+t)
        return
    if t<8.75:
        headline('How to check|*a loop',102,323,110,INK,GREEN,800,u=ramp(t,3.4,.46))
        for j,st in enumerate(['A real move each time','The same position returns','Every way out answered']):
            f=ramp(t,[4.49,5.59,7.12][j],.48)
            tick(133,669+j*98,27,GREEN,f)
            enter(st,183,682+j*98,44,INK,'body',f,707)
        mid=(1350,536);rr=238
        points=[(mid[0]+rr*cos(i*pi/2-pi/2),mid[1]+rr*sin(i*pi/2-pi/2)) for i in range(4)]
        for i,(x,y) in enumerate(points):
            a=i*pi/2-pi/2;v=ramp(t,3.55+.58*i,.6)
            arm=(x+173*cos(a),y+173*sin(a))
            u=ramp(t,6.58+.16*i,.44)
            arrow([(x,y),arm],MUTE,6,u,u,head=15)
            f=ramp(t,7.19+i*.20,.33)
            circle(*arm,29,GREEN,f);tick(*arm,19,CHALK,f)
            q=[(mid[0]+rr*cos(a+.23+l/36*1.10),mid[1]+rr*sin(a+.23+l/36*1.10))for l in range(37)]
            arrow(q,RED if i%2==0 else GREEN,8,v,v,head=20)
            f=ramp(t,3.41+.58*i,.35)
            marker(i+1,x,y,INK,49,CHALK,f)
        tc('4 moves',1350,551,55,INK,'main',305,ramp(t,5.76,.38))
        note('In four tests with deadlines, this rule saved 48% of search visits.',110,992,MUTE)
    else:
        a=ramp(t,8.76,.44);z=ramp(t,10.05,.44)
        tc('After the jump',961,244,85,INK,'main')
        for i,(f,hue,word) in enumerate([(a,GREEN,'Green'),(z,RED,'Orange')]):
            x=542+i*838
            pawn(x,551,258,i,33,0,f)
            enter(word+' can hold forever',x,712,53,hue,'body',f,755,'c')
            tick(x,779,38,hue,f)
        enter('A forced draw',960,963,111,INK,'italic',ramp(t,11.65,.66),1305,'c')
def exact(s):
    t=s.t;bg(DEEP)
    label('7 × 7    /    Four walls each',111,105,CHALK,ORANGE)
    n=42*sat((t-.25)/12.44)
    b=Board(490,515,100,tilt=10,rot=0,dark=True)
    b.replay(line42(),n,.81)
    pulse(*b.at('b1'),63,t-12.57,RED)
    tc('Perfect play     /     Turn '+str(min(42,math.ceil(n))),486,917,31,LIGHT,'mono',789)
    note('On 9 × 9 with four walls each, Orange wins in 46.',488,996,LIGHT,787,'c')
    headline('Orange wins in|*exactly 42 turns.',933,269,97,CHALK,ORANGE,908,u=ramp(t,1.38,.55))
    for j,(wrd,cue,hue,num) in enumerate([('Orange can win by 42',5.31,ORANGE,'2,565,879'),('Green can hold through 40',7.29,MINT,'485,237')]):
        a=ramp(t,cue,.5)
        tick(968,474+122*j,29,hue,a)
        enter(wrd,1026,494+122*j,49,CHALK,'body',a,778)
        enter(num+' claims checked',1026,537+122*j,28,LIGHT,'small',a,749)
    for j in range(3):
        q=ramp(t,9.85+.22*j,.48);x=1066+264*j
        col0=[ORANGE,MINT,ORANGE][j]
        if q>0:
            tc(40+j,x,833,80,col0,'main',172,q)
            cap(['Orange','Green','Orange'][j],x,883,CHALK,27,q,206,'c')
            if j<2:arrow([(x+79,804),(x+186,804)],LIGHT,4,q,q,head=14)
    cross(1330,807,80,CHALK,ramp(t,11.66,.35),8,.8)
    highlight(1516,912,154,ORANGE,ramp(t,12.13,.53))
    note('jh85 / smallgames previously found this winner.',938,997,LIGHT,857,'l')

def late(s):
    t=s.t;bg()
    label('My search    /    7 × 7, five walls each')
    if t<4.8:
        headline('One extra|*wall each',107,307,115,INK,GREEN,818,u=ramp(t,0,.4))
        for i,col in enumerate([GREEN,RED]):
            pawn(159,561+109*i,87,i,23)
            for j in range(5):
                v=1 if j!=4 else ramp(t,.36+.17*i,.5)
                rect(243+116*j,545+i*109-21*(1-v),95,29,col,6,v)
        b=Board(1350,514,107,tilt=9,labels=True)
        n=sat((t-1.11)/3.03)*11
        b.replay(LATE,n,.87)
        enter('Try a late first wall',109,866,66,INK,'body',ramp(t,1.52,.47),806)
        note('Orange walks straight down the middle.',110,991,MUTE,803,op=ramp(t,1.42,.51))
        return
    if t<12.93:
        headline('First wall on|*turn 11',107,295,99,INK,GREEN,714)
        f=ramp(t,4.87,1.05);q=ramp(t,6.42,1.23)
        enter('22,752 histories',110,561,71,INK,'main',f,688)
        arrow([(143,614),(143,696)],MUTE,8,q,q,head=23)
        enter('Merge repeats and mirrors',188,667,39,MUTE,'body',q,639)
        enter('540 positions',110,812,82,GREEN,'main',q,716)
        x0=913;y0=207
        # Initially the small stacks suggest many walks ending on the same board.
        for j in range(540):
            x=x0+(j%30)*29;y=y0+(j//30)*29
            p=ramp(t,4.85+.0012*j,.35)
            if p==0:continue
            blend=ramp(t,6.39+.0014*(j%30)*18,.75)
            for delta in [3,2,1]:
                if blend<.999:
                    r=delta*(1-blend)*6
                    rect(x-12+r,y-12-r,23,23,MUTE,4,p*.48)
            done=ramp(t,9.95+j*.0031,.28)
            hue=color(EDGE,GREEN if j<525 else AMBER,done)
            rect(x-12,y-12,23,23,hue,4,p)
        enter('525 immediate wins',910,827,58,GREEN,'main',ramp(t,10.05,.48),841)
        enter('15 to investigate',910,906,54,AMBER,'body',ramp(t,11.96,.5),858)
        note('Each square stands for one distinct position after merging.',110,1001,MUTE,1580,op=ramp(t,6.76,.48))
        return
    tc('How early can Green build?',960,296,88,INK)
    for i,(v,n) in enumerate([(11,'540 positions'),(9,'8,856 more histories'),(7,'360 positions')]):
        x=403+557*i;u=ramp(t,12.93+.26*i,.33)
        if i:arrow([(x-386,507),(x-176,507)],MUTE,7,u,u)
        enter('Turn '+str(v),x,535,81,GREEN,'main',u,408,'c')
        enter(n,x,631,36,INK,'body',u,444,'c')
    enter('Three opening pawn moves by Green let Orange win by 60.',960,868,53,INK,'bold',ramp(t,13.43,.44),1694,'c')

def hard(s):
    t=s.t;bg(DEEP)
    label('My exact result    /    One five-wall position',110,115,CHALK,GOLD)
    b=Board(1346,517,107,tilt=10,labels=True,dark=True)
    b.draw(hist=HARD,pieces=False)
    m=ramp(t,5.15,.62)
    b.tint('b3',GLOW,ramp(t,4.21,.43))
    b.route('c3 b3',GREEN,ramp(t,4.51,.56),1-.76*m,sw=.101)
    b.move('c3','b3',0,m)
    b.pawn('f6',1)
    pulse(*b.at('b3'),67,t-5.67,GREEN)
    b.wall('a3h',AMBER,ramp(t,9.92,.59))
    pulse(*b.pair('a3h'),78,t-10.44,AMBER)
    if t<6.56:
        headline('Can Orange|*win by 60?',106,310,108,CHALK,ORANGE,790,u=ramp(t,0,.43))
        for j in range(61):
            x=131+j%13*54;y=539+j//13*53
            q=ramp(t,.42+j*.052,.21)
            if j<60:
                rect(x-20,y-20,40,40,color(MID,ORANGE,q),7)
            else:
                marker('?',x,y,GOLD,22,INK,q*(1-m))
                tick(x,y,24,MINT,m)
        enter('60 of 61 replies',109,886,65,CHALK,'body',ramp(t,2.38,.42),804)
    else:
        headline('The sidestep|*buys time.',106,301,110,CHALK,MINT,794,u=ramp(t,6.56,.51))
        for j,(m0,line,c0) in enumerate([(7.71,'Green holds through 62',MINT),(9.83,'Orange wins by 64',ORANGE)]):
            q=ramp(t,m0,.62)
            tick(135,554+98*j,26,c0,q)
            enter(line,193,570+98*j,49,CHALK,'body',q,677)
        enter('Exactly 64 turns',106,877,87,GOLD,'italic',ramp(t,11.39,.45),768)
        highlight(107,922,663,GOLD,ramp(t,12.58,.81),sw=6)
    note('12 turns played before the sidestep. All deadlines count from the start.',111,1002,LIGHT,1654)

@lru_cache(maxsize=1)
def moves75():
    rows=[x for x in csv.DictReader(open('../writeup/direct-coverage.csv')) if x["walls_each"]=='5' and x['prefix']=='' and x['target_ply']=='60']
    assert len(rows)==75 and sum(x['status']!='open' for x in rows)==48
    return [(x['P1_choice'],x['status']!='open') for x in rows]

def draft(s):
    t=s.t;bg()
    label('Where I stopped    /    7 × 7, five walls each')
    if t<11.77:
        checked=t<6.64
        tone=GREEN if checked else AMBER
        header='Checked wins by turn 60' if checked else 'Proposed wins by turn 64'
        tc(header,959,257,93,INK,'main',1644)
        n=0
        for j,(q,test) in enumerate(moves75()):
            x=154+j%15*115;y=385+j//15*84
            use=test if checked else q not in ('d2','b2h','e2h')
            k=ramp(t,(.67+.067*j)if checked else (6.64+.021*j),.34) if use else 0
            if k>=.6:n+=1
            color0=color(PALE,tone,k)
            rect(x-51,y-36,102,72,color0,8)
            tc(q,x,y+12,36,INK if k<.49 else CHALK,'mono',88)
            if not checked and not use:rect(x-51,y-36,102,72,RED,8,ramp(t,8.48,.53),5)
        text(f'{n} / 75',107,915,130,tone,'main',mw=590)
        if checked:
            enter('Directly verified',813,852,69,GREEN,'body',ramp(t,1.15,.48),962)
            enter('Includes two reflected moves',818,924,39,MUTE,'body',ramp(t,1.56,.49),942)
        else:
            enter('Unverified',813,852,73,RED,'body',ramp(t,6.67,.43),962)
            enter('The combined check stopped early.',818,924,39,MUTE,'body',ramp(t,9.52,.46),921)
        note('Each tile is one opening move. These counts cannot tell us how much work is left.',111,1014,MUTE)
        return
    headline('Three starts,|*one puzzle',104,290,109,INK,RED,787,u=ramp(t,11.8,.4))
    for j,(k,sub) in enumerate([('d2','Walk forward'),('b2h','Build on the left'),('e2h','Mirror to the right')]):
        f=ramp(t,11.81+j*.39,.48)
        x=111;y=517+j*110
        letterbox(x,y,140,75,k,INK,CHALK,40,f,12)
        enter(sub,x+173,y+55,43,INK,'body',f,477)
        arrow([(729,y+38),(819,y+38),(902,660)],MUTE,5,f,f,head=16)
    b=Board(1350,510,106,tilt=11,labels=True)
    b.draw(hist=JOINT)
    b.wall('c5h',AMBER,ramp(t,13.43,.57),ghost=True)
    enter('Can Orange build here and win?',113,944,48,RED,'main',ramp(t,13.5,.57),778)
    note('Dashed wall = proposed reply',1355,1000,MUTE,806,'c',ramp(t,13.5,.5))
def open_results(s):
    t=s.t;bg(DEEP)
    label('What I proved    /    From the starting position',111,116,CHALK,GOLD)
    if t<3.86:
        headline('Five walls each.|*Who wins?',104,347,118,CHALK,ORANGE,864,u=ramp(t,0,.53))
        b=Board(1365,533,104+2*s.p,tilt=26-t*.96,rot=10-.52*t,dark=True)
        b.replay('',0)
        enter('Still open',106,784,113,MINT,'italic',ramp(t,2.52,.36),737)
        return
    tc('No guaranteed win through these turns',960,275,79,CHALK,'main',1667)
    for k,(x,name1) in enumerate(zip([264,640,1136,1559],['Board','Walls each','Green','Orange'])):
        cap(name1,x,394,[LIGHT,LIGHT,MINT,ORANGE][k],34,1,351,'c')
    for j,(times,row) in enumerate([([3.93,3.98,5.36,7.03],['7 × 7','5','49','52']),([8.11,8.19,8.36,8.56],['7 × 7','10','33','36']),([9.49,10.05,11.17,12.03],['9 × 9','10','41','44'])]):
        y=505+j*151
        ln((126,y-76),(1797,y-76),MID,3,ramp(t,times[0],.39))
        for i,(x,k) in enumerate(zip([264,640,1136,1559],row)):
            f=ramp(t,times[i],.51)
            enter(k,x,y+31,76 if i<2 else 92,[CHALK,CHALK,MINT,ORANGE][i],'main',f,332,'c')
    enter('Green wins, Orange wins or a draw?',960,986,65,GOLD,'italic',ramp(t,13.31,.61),1648,'c')
# install via __getattr__ to avoid shadowing the builtin open
def __getattr__(name):
    if name=='open': return open_results
    raise AttributeError(name)
def close(s):
    t=s.t;bg(DEEP)
    if t<4.89:
        circgrid(1395,536,442,CHALK,t,.079)
        b=Board(1378,535,104+t,tilt=32-1.37*t,rot=-15+t,dark=True)
        b.draw(hist=PUZZLE)
        b.wall('d6h',AMBER,ramp(t,.4,.59),ghost=True)
        pulse(*b.pair('d6h'),95,t-2.9,GOLD)
        label('The question I kept asking',114,130,CHALK,ORANGE)
        headline('What would|have to change|*to break|*this plan?',105,346,110,CHALK,ORANGE,789,u=ramp(t,.57,1.73))
        return
    if t<9.20:
        tc('One plan can fit many boards.',960,196,86,CHALK,'main',1625)
        for i,wall in enumerate(['a2v','b2h','e4h','b6v','a5h','f2v','a4v','e6h','f6v','f3h','a1h','c1v','b5h','e5v','b3v','a6h','a3h','f1v','c6v','f6h','a4h']):
            f=ramp(t,4.92+.092*i,.54)
            if f<.01:continue
            x=230+i%7*243;y=370+i//7*223+20*(1-f)
            b=Board(x,y,27.1,tilt=8)
            with alpha(f):
                b.draw(walls=[wall],pieces=False,shadow=False)
                b.route('d3 d4',GREEN,ramp(t,5.5+.09*i,.54),sw=.144)
                b.pawns('d3','d5')
        note('Here, the same step stays open in every example.',960,994,LIGHT,1513,'c')
        return
    u=ramp(t,10.39,.85)
    b=Board(1357,534,107+2.7*(t-9.2),tilt=16+1.3*(t-9.2),rot=2*(t-9.2),dark=True)
    b.draw(hist=HARD,pieces=False)
    b.tint('b3',GLOW,ramp(t,9.63,.37))
    b.route('c3 b3',GREEN,ramp(t,9.92,.43),1-.63*u,sw=.115)
    b.move('c3','b3',0,u)
    b.pawn('f6',1)
    pulse(*b.at('b3'),72,t-11.03,GREEN)
    label('One exception',110,126,CHALK,GOLD)
    headline('A single step|*changes|*the answer.',103,339,119,CHALK,MINT,814,u=ramp(t,9.36,.71))
    text('60',108,885,127,ORANGE,'mono',op=ramp(t,9.89,.43))
    cross(186,836,91,CHALK,ramp(t,11.17,.41),9)
    arrow([(330,838),(547,838)],GOLD,12,ramp(t,11.26,.52))
    enter('64',615,885,127,CHALK,'mono',ramp(t,11.57,.52),228)
    rect(0,0,W,H,DEEP,0,ramp(t,s.dur-.6,.61))
def credits(s):
    t=s.t;bg(DEEP);intro=ramp(t,0,.49)
    label('Sources and credits',111,120,CHALK,ORANGE,intro)
    headline('Solving|*Quoridor',102,362,129,CHALK,ORANGE,731,u=intro)
    pawn(260,786,252,0,29,17*sin(t*.71),ramp(t,.11,.62))
    pawn(535,790,252,1,29,17*cos(t*.85),ramp(t,.25,.62))
    ln((831,161),(831,886),MID,3,intro)
    for i,(line0,face0,sz,c,y) in enumerate([
     ('Where it started','main',55,CHALK,203),
     ('Grant Slatton, “Solving Quoridor”','body',43,MINT,282),
     ('grantslatton.com/solving-quoridor','mono',33,LIGHT,344),
     ('Earlier work','main',55,CHALK,482),
     ('jh85 / smallgames','body',42,LIGHT,563),
     ('Not-Ethan / barricades','body',42,LIGHT,630),
     ('napolocreed / quoridor_3x9','body',42,LIGHT,697),
     ('1GeV / quoridor-research','body',42,LIGHT,764),
     ('Voice synthesized locally with Kokoro','body',33,CHALK,895),
     ('Original diagrams, animation and score','body',33,CHALK,950)]):
        enter(line0,917,y,sz,c,face0,ramp(t,.01+.061*i,.49),908,dy=14)
    rect(0,0,W,H,BLACK,0,ramp(t,s.dur-.71,.7))
