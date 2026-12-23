#!/usr/bin/env python3
"""Turn a collection of legal moves into ordering hints for the 7x7 solver."""
from seven_order import Position,CELLS,WALLS,check,reflected
from order_gate import finish_now
from replay import replay
from pathlib import Path
import argparse

def encode(s,player):
    if s in CELLS:
        x,y=CELLS[s]
        return 128+x+7*(y if player==1 else 6-y)
    x,y,v=WALLS[s]
    return x+6*(y if player==1 else 5-y)+64*(v=='v')

def advise(s,m,player=2,reflect=False):
    check(m in finish_now(s) or s.apply(m),s,m)
    for pos,action in ([(s,m),(s.flip(),reflected(m))] if reflect else [(s,m)]):
        a,b=player-1,2-player
        x,y=(encode(pos.pawns[p],player)-128 for p in (a,b))
        i,j=(pos.stock[p] for p in (a,b))
        state=1+x+(y<<7)+(i<<14)+(j<<19)+(int(pos.who==a)<<24)
        h,v=[sum(1<<(encode(w,player)&63) for w in pos.walls if w[-1]==o) for o in 'hv']
        yield f'{h:x} {v:x} {state} {encode(action,player)}'

def output(lines,player,stock,reflect,respond):
    items={}
    for line in lines:
        if not line.strip() or line.startswith('#'):continue
        path=line.split()
        action=path.pop()
        s=Position(stock=(stock,stock))
        for m in path:
            s=s.apply(m)
            check(s,path)
        if respond:
            choices=[(q,action) for j,q in s.legal() if q.apply(action)]
        else:
            replay(7,7,stock,s.who+1,[*path,action],complete=action in finish_now(s))
            choices=[(s,action)]
        for q,m in choices:
            for hint in advise(q,m,player,reflect):
                key,value=hint.rsplit(' ',1)
                items[key]=value
    for k,v in items.items():print(k,v)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('history',nargs='+',type=Path)
    p.add_argument('--player',type=int,choices=[1,2],default=2)
    p.add_argument('--stock',type=int,choices=range(11),default=5)
    p.add_argument('--reflect',action='store_true')
    p.add_argument('--respond',action='store_true',help='try last action after each possible intervening move')
    opt=p.parse_args()
    output((row for path in opt.history for row in path.read_text().splitlines()),opt.player,opt.stock,opt.reflect,opt.respond)
