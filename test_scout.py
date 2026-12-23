#!/usr/bin/env python3
"""Check the restricted delay calculation independently of any game proof."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess as sp
from random import Random
from seven_order import Position, check, CELLS, WALLS, NAMES, ADJ, CUT, edge, blocked

def distance(s,who,route=False):
    a=CELLS[s.pawns[who]]
    todo=[a];seen={a:None}
    denied=blocked(s.walls)
    for v in todo:
        if v[1]==6*(1-who):
            p=[]
            while seen[v] is not None:
                p.append(edge(v,seen[v]));v=seen[v]
            return set(p) if route else len(p)
        for t in ADJ[v]:
            if t not in seen and edge(v,t) not in denied:
                todo.append(t);seen[t]=v
    raise AssertionError('no path')

def starts(line):
    n,*moves=line.split()
    state=Position(stock=(10,10))
    for m in moves:
        state=state.apply(m)
        check(state,line)
    check(int(n)==2-state.who)
    return state

def steps(s):
    # Include terminal moves, absent from seven_order.Position.apply.
    who=s.who
    x,y=[CELLS[s.pawns[a]] for a in (who,1-who)]
    denied=blocked(s.walls)
    def neighbors(p):
        return {q for q in ADJ[p] if edge(p,q) not in denied}
    land=neighbors(x)
    if y in land:
        land.remove(y)
        back=(2*y[0]-x[0],2*y[1]-x[1])
        nexts=neighbors(y)
        land |= {back} if back in nexts else nexts-{x}
    for v in land:
        if v[1]==6*(1-who):
            yield None
        else:
            t=s.apply(NAMES[v]);check(t)
            yield t

def scores2(s):
    # Terminal evaluation after the defender's second wall.
    def last(s):
        if s is None:return 0
        runner=1-s.who
        route=distance(s,runner,True)
        best=len(route)
        for w in WALLS:
            if CUT[w]&route and (t:=s.apply(w)):
                best=max(best,distance(t,runner))
        return best
    for m in WALLS:
        if (p:=s.apply(m)):
            d=distance(p,p.who)
            cost=min(last(t) for t in steps(p))
            if cost>d:
                for w in WALLS:
                    if (q:=p.apply(w)):
                        cost=min(cost,last(q))
                        if cost==d:break
            yield m,(cost+1,d)

def run(engine,lines,d,mask,cut):
    r=sp.run([engine,str(d),str(mask),str(cut)],input='\n'.join(lines)+'\n',text=True,stdout=sp.PIPE,check=True)
    by={}
    for line in r.stdout.splitlines():
        if line.startswith('from '):
            q=line[5:].split(' d=')[0]
            check(q not in by)
            by[q]={}
        else:
            score,move=line.split()
            check(move not in by[q] and move in WALLS)
            by[q][move]=tuple(map(int,score.split('/')))
    check(list(by)==lines)
    return by

def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument('--engine',type=Path,default=Path('build/scout'))
    arg.add_argument('--full',action='store_true')
    opt=arg.parse_args()
    base=Path('proof-inputs/scout.lines').read_text().splitlines()
    tests=base+['2','1 d2','1 d2 d2h b6h','2 d2 d6 d3 d5','1 d2 d6 d3 d5 d4',
                '2 d2 d6 d3 d5 d4 d3','1 d2 d6 d3 d5 d4 c5h c5','1 c1']
    rng=Random(1)
    for _ in range(24 if opt.full else 6):
        s=Position(stock=(10,10));path=[]
        for _ in range(rng.randrange(5,16)):
            legal=list(s.legal())
            if not legal:break
            opts=([t for t in legal if t[0] in CELLS] if rng.randrange(2) else [])
            m,s=rng.choice(opts or legal);path.append(m)
        if s.stock[s.who]>=3:tests.append(' '.join([str(2-s.who),*path]))
    check(len(tests)==len(set(tests)))
    n=0
    for d in [1,2,3]+([4] if opt.full else []):
        lines=tests if d<=3 else base
        ref=run(opt.engine,lines,d,0,0)
        for line in lines:
            s=starts(line)
            possible={m:distance(t,1-s.who) for m in WALLS if (t:=s.apply(m))}
            check(possible=={m:p[1] for m,p in ref[line].items()})
            if d==1:check(all(u==v for u,v in ref[line].values()))
        if d==2:
            for i in [0,14]+([11,12,16,19,21] if opt.full else []):
                line=lines[i]
                expect=dict(scores2(starts(line)))
                check(expect==ref[line],line,{m:v for m,v in expect.items() if ref[line][m]!=v})
                n+=len(expect)
        best={l:{m:v for m,v in row.items() if v[0]==max(q[0] for q in row.values())} for l,row in ref.items()}
        for mask in range(4):
            if mask:check(run(opt.engine,lines,d,mask,0)==ref,d,mask,'scores')
            check(run(opt.engine,lines,d,mask,1)==best,d,mask,'best')
        print('Depth',d,'positions',len(lines),'scores',sum(map(len,ref.values())),
              'best walls',sum(map(len,best.values())),'matched in all four modes',flush=True)
    bad=['','3','1','2 d2','x','2 3','2 a0 a2','1 d1','2 d2 d3','2 c1h c1v','2 d2 d6 d3 d5 d4 d3 d5 d2 d6 d1']
    invalid=[('1','1','1',s) for s in bad if s]+[(d,m,c,'2') for d,m,c in [('0','1','1'),('6','1','1'),('2','4','1'),('1','1','2'),('a','1','0'),('2x','0','0')]]
    for d,m,c,s in invalid:
        p=sp.run([opt.engine,d,m,c],input=s+'\n',capture_output=True,text=True)
        check(p.returncode==2 and not p.stdout,d,m,c,s)
    print(n,'two-wall scores agreed with independent Python minimax.',len(invalid),'invalid inputs rejected.')
if __name__=='__main__':main()
