from .board import *
from .opening import dotmatrix

def back(s):
    t=s.t;bg()
    label('Established method    /    Retrograde analysis')
    b=Board(518,560,136-9*s.p,5,rot=4*(1-s.a(0,delay=1,d=2.2)),tilt=15-7*s.p)
    a='d4';o='b3'
    step=s.a(1,'win',-.71,.78)
    pick=s.a(2,'every',-.74,1.14)
    b.surface_board(colmap={'d5':(MINT,step)})
    for j,m in enumerate(['a2h','d2v']):b.wall(m,u=ramp(t,.78+.74*j,.42))
    b.route('d4 d5',GREEN,step,sw=.094)
    for k in ('a3','b4','c3'):b.route(['b3',k],RED,pick,sw=.06)
    b.pawns(a,o)
    if t<6.66:
        headline('Start at|*the finish.',997,367,130,INK,GREEN,763,u=ramp(t,0,.5))
        cap('Two walls down',1005,662,MUTE,31,op=s.a(0,'start'))
        enter('Green can win in one step.',1002,816,51,GREEN,'main',s.a(1,delay=.46),798)
        pulse(*b.at('d5'),78,t-5.22,GREEN)
    else:
        tc('Every reply loses.',1410,262,87,INK,'main',780)
        for i,k in enumerate(['a3','b4','c3']):
            v=ramp(t,7.44+i*.43,.56)
            if v>0:
                x=1110+i*291
                with trans(x,536,.78+.22*v),alpha(v):
                    q=Board(0,0,49,5)
                    q.draw(a=a,b=k,walls='a2h d2v')
                    q.route(['d4','d5'],GREEN,s.a(2,'green',-.6+i*.25,.55))
                    q.pawn('d4')
                    tick(0,196,26,GREEN,s.a(2,'wins',-.38+i*.2))
        enter('Pass the win back one turn.',1410,866,47,GREEN,'body',s.a(2,'repeat',-.48),801,'c')
    note('Five by five   /   Both walls spent. Orange has just three legal moves here.',110,995,MUTE)

def layers(s):
    t=s.t;bg()
    label('My implementation    /    Solver 1')
    tc('Use the layer you just solved',960,247,90,INK,'main',1690)
    # From the most walls placed to none.
    for j,word in enumerate(('2 placed','1 placed','Empty board')):
        x=375+584*j
        u=1 if not j else (ramp(t,.33,1.06) if j==1 else ramp(t,5.04,1.01))
        if u>0:
            with alpha(u):
                b=Board(x,536+26*(1-u),78,5,tilt=26)
                ws=['a2h','d2v'][:2-j]
                b.draw(a='d4',b='b3',walls=ws)
                if j==1:
                    b.wall('d2v',AMBER,ghost=True,u=1-s.a(0,'answer',-.26,.6))
                cap(word,x,809,MUTE,31,anchor='c')
                if j<2:
                    v=s.a(0,'already' if 'already' in s.rows[0]['text'] else 'completed',-.47,.53) if j==0 else s.a(1,'back',-.06,.58)
                    if v:arrow([(x+236,536),(x+338,536)],GREEN,10,v)
    if .45<t<1.6:
        lift=ramp(t,.45,1.15)
        with trans(-580*(1-lift),-136*sin(pi*lift)):
            Board(959,536,78,5,tilt=26).wall('d2v',RED,fade=1-ramp(lift,.73,.22))
    if t<7.2:
        note('Each placement points to an answer in the layer to its left.',960,974,MUTE,1570,'c',s.a(0,'answer',-.15))
    else:
        for i,(a,b,c) in enumerate([('Winner','Shortest guaranteed time',GREEN),('Defender','Longest possible delay',RED)]):
            x=175+i*854;u=s.a(2,'winner' if i==0 else 'losers',-.55,.46)
            cap(a,x,916,c,26,u)
            enter(b,x,991,49,INK,'body',u,777)
        ln((960,879),(960,1010),EDGE,3,s.a(2,'counted',-.24))

def cut(s):
    t=s.t;bg(DEEP)
    label('My implementation    /    Solver 2',108,116,CHALK,MINT)
    if t<6.4:
        headline('An extra wall|*can wait.',960,337,121,CHALK,MINT,1563,u=ramp(t,0,.57),anchor='c')
        for i in range(7):
            x=415+181*i
            v=ramp(t,1.00+i*.29 if i<6 else 4.52,.46)
            h=s.a(0,'ignore',-.15,.67) if i==6 else 0
            with trans(x,678+50*(1-v)+71*h,1,(-8+4*sin(2*t)) if i==6 else -8):
                rect(-46,-111,103,238,BLACK,12,.29*v*(1-h))
                rect(-55,-125,105,227,color(TEAL,MID,h) if i!=6 else color(GOLD,MID,h),12,v)
                ln((-35,-109),(-35,81),CHALK,3,.54*v)
                tc(i+1,0,21,56,INK,'mono',op=v)
                if i==6:cross(0,-2,67,ORANGE,h,9)
        enter('The old six-wall strategy still works.',960,976,54,CHALK,'body',s.a(0,'six',-.15),1500,'c')
    else:
        b=Board(333,558,84,3,9,tilt=4,dark=True)
        b.draw(hist='')
        tc('3 × 9',1174,310,134,CHALK,'main')
        cap('Orange keeps ten walls',1174,410,ORANGE,33,s.a(1,'against',-.25),anchor='c')
        crossing=s.a(1,'wins',-.03,.46)
        for i in range(11):
            x=634+i*108;u=ramp(t,7.31+.095*i,.37)
            c=ORANGE if i<6 else MINT
            if u>0:
                rect(x-47,523,94,122,color(MID,c,s.a(1,'loses' if i<6 else 'wins',-.29,.46)),8,u)
                tc(i,x,605,53,INK if t>(9.34 if i<6 else 10.44) else CHALK,'mono',op=u)
        x=mix(1174,1282,crossing);u=s.a(1,'loses',-.48,.45)
        if u:rect(x-53,510,106,148,CHALK,12,u,5)
        cap('Walls available to Green',1174,735,LIGHT,28,op=s.a(1,delay=.9),anchor='c')
        enter('5 loses',937,913,84,ORANGE,'main',s.a(1,'loses',-.32),410,'c')
        enter('6 wins',1430,913,84,MINT,'main',s.a(1,'wins',-.33),410,'c')

def boundary(s):
    t=s.t;bg()
    if t<7.93:
        label('My solver    /    Two cutoffs')
        tc('Divide six walls between two players',960,259,80,INK,'main',1710)
        x0=507;dx=185
        for j,c in enumerate([GREEN,RED]):tr(['Green','Orange'][j],361,434+j*111,50,c,'body')
        a=s.a(0,'winning',-.64,.59)
        z=s.a(0,'stops',-.25,.57)
        for i in range(7):
            x=x0+i*dx;u=ramp(t,.4+.14*i,.62)
            for k in (0,1):
                y=414+111*k
                rect(x-76,y-54,152,91,PALE,8,u)
                tc((6-i) if k else i,x,y+11,54,INK,'mono',op=u)
            q=a if i>=4 else z
            col=GREEN if i>=4 else (BLUE if i==3 else RED)
            rect(x-76,618,152,114,col,8,q)
            tc('Win' if i>=4 else 'Draw' if i==3 else 'Loss',x,688,44,CHALK,'body',op=q)
        for i,(q,txt,col,where) in enumerate([(a,'First win',GREEN,4),(z,'First non-loss',BLUE,3)]):
            x=x0+dx*(where-.5)
            if q>0:
                ln((x,336),(x,776),col,5,q,[12,12])
                p=(x+(49 if i==0 else -49),850)
                text(txt,*p,51,col,'main','l' if i==0 else 'r',op=q)
                ln((x,778),(x,838),col,5,q)
        note('Illustrative outcomes from Green’s point of view. A draw needs its own range.',960,995,MUTE,1610,'c')
    else:
        label('In Slatton’s table    /    5 × 5')
        tc('What if both players get one more?',960,255,86,INK,'main',1680)
        for j in range(2):
            x=521+j*883
            b=Board(x,542,75,5,tilt=14)
            b.draw(hist='')
            tc(str(4+j)+' walls each',x,817,51,INK,'main')
            enter(['Orange in 38 turns','Green in 25 turns'][j],x,943,67,[RED,GREEN][j],'italic',s.a(1,'five',-.06+j*1.03,.6),770,'c')
        arrow([(800,535),(1116,535)],INK,9,s.a(1,'both',-.08,.8))
        enter('+1 each',960,467,45,INK,'mono',s.a(1,'both'),302,'c')

def storage(s):
    t=s.t;bg(DEEP)
    label('My calculation    /    6 × 6 with ten walls each',107,112,CHALK,GOLD)
    if t<5.96:
        u=s.a(0,'over',-.36,1.22)
        for i in range(12):
            q=ramp(t,.02*i,.78)
            x=280+i*123;y=466-10*i
            with alpha(q):
                b=Board(x,y+130*(1-q),46,6,rot=-15,tilt=49)
                b.draw(a='d1',b='d6',walls=['b4h a1v','c5h a1h','d2h d5h','e1h a5v'][i%4])
        enter('45,352,818,127,764',960,783,153,CHALK,'main',u,1680,'c')
        enter('Positions counted, including different splits of the remaining walls',960,926,44,LIGHT,'body',u,1660,'c')
    else:
        cap('One byte per position, kept all at once',960,261,LIGHT,29,anchor='c')
        enter('45 terabytes',960,488,184,CHALK,'main',s.a(1,delay=-.18,d=.86),1670,'c')
        q=s.a(1,'forty',-.39,.92)
        for i in range(168):
            x=203+36*(i%43);y=569+(i//43)*42
            v=ramp(q,i/209,.22)
            rect(x,y,28,31,ORANGE,4,v)
        z=s.a(1,'had',-.28,.56)
        rect(204,789,3,40,MINT,1,z)
        ln((205,809),(326,859),MINT,3,z)
        enter('32 GiB of disk',377,902,91,MINT,'main',z,1201)
        enter('About one part in 1,320',384,989,41,LIGHT,'body',z,1201)

def pack(s):
    t=s.t;bg()
    label('Engineering    /    Adapting standard tools')
    if t<4.77:
        headline('Keep only|*what’s next.',104,339,119,INK,GREEN,751)
        text('Group by wall placement',114,639,47,INK,'body',mw=764)
        enter('Read one batch at a time',114,730,47,INK,'body',s.a(0,'worked',-.21),765)
        enter('Free the space and repeat',114,821,47,GREEN,'body',s.a(0,'recycled',-.36),769)
        for j in range(4):
            q=ramp(t,2.4+j*.44,.65)
            x=1020+211*j
            for i in range(3):
                y=348+i*175
                b=Board(x,y-42*q,27,5,tilt=26)
                u=sat(ramp(t,.04*(3*j+i),.29)*(1-q))
                if u>0:
                    with alpha(u):b.draw(walls=['a3h','a2v','b1h','c3v'][j]+' '+['d2h','d3h','d1h'][i])
                if q>0:
                    rect(x-70,y-50,140,100,GLOW,6,q)
                    tick(x,y,30,GREEN,q)
            cap('Block '+str(j+1),x,874,GREEN,25,anchor='c')
        note('Independent groups could be solved at the same time.')
    elif t<9.5:
        tc('Visit neighboring squares together',960,257,82,INK,'main',1660)
        q=ramp(t,4.87,2.3)
        for i in range(24):
            row=i//6;k=i%6
            x=269+105*(k if row%2==0 else 5-k)
            y=407+row*108
            col=GREEN if i<9 else (RED if i<14 else GREEN)
            u=ramp(q,i/25,.10)
            rect(x-47,y-47,94,94,color(PALE,col,u),8)
            if u:tc('G' if col==GREEN else 'O',x,y+15,45,CHALK,'mono',op=u)
            if i>=1:arrow([last,(x,y+32)],CHALK,3,u,u*.70,head=-1)
            last=(x,y+32)
        arrow([(908,566),(1059,566)],INK,9,s.a(1,'squeezed',-.46,.69))
        for j,(n,col) in enumerate(zip([9,5,10],[GREEN,RED,GREEN])):
            x=1225+200*j
            z=ramp(t,6.83+j*.47,.55)
            rect(x-75,468,150,194,col,10,z)
            tc('×'+str(n),x,588,60,CHALK,'main',op=z)
        tc('24 results',532,901,52,INK,'body')
        enter('3 runs',1424,901,52,GREEN,'body',s.a(1,'short',-.65),620,'c')
        note('A small example of run-length encoding.')
    else:
        headline('Many answers|*at once.',104,335,106,INK,GREEN,776)
        for i in range(4):
            y=280+142*i
            cap('Core '+str(i+1),926,y+11,MUTE,26,anchor='r')
            for j in range(10):
                u=ramp(t,9.58+i*.21+j*.09,.36)
                v=ramp(t,11.88+i*.46,.43)
                col=GREEN if (j*7+i)%9>3 else RED
                rect(976+j*83,y-48,74,96,color(EDGE,col,v),6,u)
                if v:tc('G' if col==GREEN else 'O',1013+j*83,y+10,31,CHALK,'mono',op=v)
            v=ramp(t,14.4+i*.29,.44)
            tick(1832,y,25,GREEN,v)
        cap('607,100 layouts  /  Sample',109,666,MUTE,27,op=s.a(2,'cores'))
        enter('16.86 s',103,809,84,INK,'main',s.a(2,'blocks',-.69),313)
        arrow([(428,780),(539,780)],MUTE,7,s.a(2,'one',-.24))
        enter('7.89 s',577,809,84,GREEN,'main',s.a(2,'instruction',-.13),299)
        enter('Parallel blocks + compression',109,911,40,MUTE,'body',s.a(2,'many',-.92),820)
        if t>=14.25:
            u=ramp(t,14.25,.53)
            enter('1,753 matching restart files',1422,915,42,GREEN,'body',u,780,'c')

def table(s):
    t=s.t;bg(DEEP)
    label('Results    /    Slatton’s table',109,111,CHALK,MINT)
    if t<4.19:
        dotmatrix(1469,530,738,ramp(t,-.16,.93),1,s.a(0,'table',-.66,.57),True)
        headline('Two programs.|*One answer.',102,326,108,CHALK,MINT,831,u=ramp(t,0,.53))
        enter('3,757 / 3,757',108,710,123,CHALK,'main',s.a(0,'agreed',-.07,.82),858)
        enter('First moves agreed',115,809,50,MINT,'body',s.a(0,'every',-.26))
        note('181 published results reproduced, including the 8 × 3 draw.',111,980,LIGHT,1150)
    else:
        enter('Six blanks. Six wins for Green.',960,244,89,CHALK,'main',s.a(1,delay=-.1),1660,'c')
        for j,(size,stock,num,m) in enumerate([('4 × 7','7, 8, 9 or 10 walls each',31,'c'),('3 × 9','9 or 10 walls each',35,'b')]):
            x=250+j*882
            b=Board(x+8*j,589,68 if j==0 else 56,4-j,7+2*j,tilt=5,dark=True)
            b.surface_board()
            q=s.a(1,'thirty one' if j==0 else 'thirty five',-.27,.59)
            b.tint(m+'2',GLOW,q)
            b.pawn(m+str(7+2*j),1)
            b.move(m+'1',m+'2',0,q)
            text(size,x+201,467,92,CHALK,'main')
            text(stock,x+200,541,41,LIGHT,'body',mw=554)
            enter(str(num)+' turns',x+195,713,100,MINT,'italic',q,512)
            enter('Start on '+m+'1. Move to '+m+'2.',x+200,800,37,CHALK,'body',q,516)
        ln((955,348),(955,865),LIGHT,2,.48)
        enter('The 3 × 9 winners were reported earlier by napolocreed / quoridor_3x9.',960,973,35,LIGHT,'body',s.a(2,delay=-.28),1720,'c')

def six(s):
    t=s.t;bg()
    if t<6.57:
        label('My results    /    6 × 6 with ten walls each')
        headline('Just four|*winning starts',105,342,112,INK,GREEN,800,u=ramp(t,0,.54))
        text('53 choices in all',112,595,49,MUTE,'body')
        b=Board(1373,522,116,6,rot=-6+6*s.a(0,'four',-.65,1.),tilt=16-12*s.a(0,'four',-.65),labels=True)
        b.draw(hist='',pieces=False)
        b.route('d1 d2',GREEN,s.a(0,'walk',-.17,.46))
        b.pawns('d1','d6')
        for i,word in enumerate(['d2','a1h','e1h','d5h']):
            u=ramp(t,3.8 if i==0 else 4.75+i*.22,.43)
            if i>0:b.wall(word,AMBER,ghost=True,u=u)
            enter(word,111+182*i,787,65,GREEN if i==0 else AMBER,'mono',u,160)
        note('Choose one move. The fastest win here is unknown.',112,976,MUTE,1200)
    else:
        label('My results    /    Equal supplies')
        tc('Across all board sizes',960,213,81,INK,'main',1650)
        tc('Includes the original 187 games',960,291,39,MUTE,'body',1645)
        passed=s.a(1,delay=-.15,d=2.7)
        spans=(109,116,1);cols=(GREEN,RED,BLUE)
        for i in range(226):
            r=i//38;c=i%38
            x=158+c*43.2;y=378+r*47
            u=sat((passed*240-i)/13)
            rect(x-17,y-17,34*u,34*u,GREEN if i<109 else RED if i<225 else BLUE,6)
        for j,(n,txt) in enumerate(zip(spans,('Green wins','Orange wins','draw'))):
            x=[412,1002,1572][j]
            tc(str(round(n*passed))+' '+txt,x,761,53,cols[j],'main',535)
        enter('226 settled',960,933,118,INK,'italic',s.a(1,'two',-.46,.69),1430,'c')
        note('On both 7 × 7 and 9 × 9, Orange wins with 0, 1, 2, 3 or 4 walls each.',960,1017,MUTE,1700,'c',s.a(1,delay=.33))
