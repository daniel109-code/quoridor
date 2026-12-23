#!/usr/bin/env python3
"""Find equal positions reached in different orders in the 7×7 five-wall proof search."""
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import csv
from dataclasses import dataclass
from functools import lru_cache
import io
from pathlib import Path
import re
from seven import decode, check
from seven_progress import cases,collect,reflected
from replay import replay

CELLS={f'{c}{r}':(i,r-1) for i,c in enumerate('abcdefg') for r in range(1,8)}
WALLS={f'{c}{r}{o}':(i,r-1,o) for i,c in enumerate('abcdef') for r in range(1,7) for o in 'hv'}
NAMES={v:k for k,v in CELLS.items()}
def edge(x,y):
    return min(x,y),max(x,y)
def edges(wall):
    x,y,o=WALLS[wall]
    return frozenset(edge((x+i*(o=='h'),y+i*(o=='v')),(x+i*(o=='h')+(o=='v'),y+i*(o=='v')+(o=='h'))) for i in [0,1])
CUT={w:edges(w) for w in WALLS}
FIXED=frozenset(CELLS.values())
ADJ={p:frozenset(q for q in FIXED if abs(p[0]-q[0])+abs(p[1]-q[1])==1) for p in FIXED}

@lru_cache(maxsize=16384)
def blocked(placed):
    return frozenset().union(*(CUT[k] for k in placed))

def reaches(start,target,w):
    todo=[start];seen=set(todo)
    while todo:
        t=todo.pop()
        if t[1]==target:return True
        for z in ADJ[t]:
            if z not in seen and edge(t,z) not in w:
                todo.append(z);seen.add(z)
    return False

@dataclass(frozen=True,order=True)
class Position:
    pawns:tuple=('d1','d7')
    stock:tuple=(5,5)
    who:int=0
    walls:tuple=()
    def flip(self):
        return Position(tuple(map(reflected,self.pawns)),self.stock,self.who,tuple(sorted(map(reflected,self.walls))))
    def normal(self):
        return min(self,self.flip())
    def apply(self,action):
        a,b=self.who,1-self.who
        p,q=CELLS[self.pawns[a]],CELLS[self.pawns[b]]
        walls=blocked(self.walls)
        if action in WALLS:
            if not self.stock[a] or any(h[:2]==action[:2] for h in self.walls) or CUT[action]&walls:return None
            more=walls|CUT[action]
            if not reaches(p,6*b,more) or not reaches(q,6*a,more):return None
            supplies=list(self.stock);supplies[a]-=1
            return Position(self.pawns,tuple(supplies),b,tuple(sorted((*self.walls,action))))
        z=CELLS[action]
        if z==q or z[1]==6*b:return None
        if z not in ADJ[p] or edge(p,z) in walls:
            if q not in ADJ[p] or edge(p,q) in walls:return None
            arrive=(q[0]*2-p[0],q[1]*2-p[1])
            if arrive in FIXED and edge(q,arrive) not in walls:
                if z!=arrive:return None
            elif z==p or z not in ADJ[q] or edge(q,z) in walls:return None
        updated=list(self.pawns);updated[a]=action
        return Position(tuple(updated),self.stock,b,self.walls)
    def legal(self):
        for move in [*CELLS,*WALLS]:
            state=self.apply(move)
            if state:yield move,state

def play(path,*,stock=5):
    s=Position(stock=(stock,stock))
    for m in path:
        s=s.apply(m)
        check(s is not None, path)
    return s

def audit(s,prefix):
    moves=dict(s.legal())
    for move in [*CELLS,*WALLS]:
        try:replay(7,7,5,2,[*prefix,move],complete=False)
        except ValueError:check(move not in moves,prefix,move)
        else:check(move in moves,prefix,move)
    return len(moves)

def source_claims(case):
    with redirect_stdout(io.StringIO()):
        rows=collect(case)
    return {i:(m,ref,claim) for k,x,r,t,i,status,m,bound,ref,claim in rows if status!='open' and m and bound<=case.deadline}

def order(case,*,verify=False):
    base=case.prefix.split();target=case.deadline
    planned=source_claims(case)
    response='d6' if not base else 'd4'
    s=play(base);check(s.who==0)
    if verify:audit(s,base)
    seen=set()
    histories={}
    firsts={}
    for i,after in s.legal():
        reply=planned[i][0] if i in planned else response
        pos=after.apply(reply)
        check(pos is not None and pos.who==0,(i,reply))
        firsts[i]=pos
        path=(*base,i,reply)
        if verify:
            replay(7,7,5,2,path,complete=False)
            audit(pos,path)
        for j,final in pos.legal():
            check(final.who==1)
            key=final.normal()
            histories[(*path,j)]=key
            if i in planned:seen.add(key)
    start=len(seen)
    # Individual checks in the higher-resolution search on a specific first move.
    # Every audited action is checked against the current board and prefix.
    for f in sorted(Path('results').glob(f'coverage-7-7-5-{target}.order-*.log')):
        lines=f.read_text().split('\n')[:-1]
        if not lines:continue
        d=target//2-len(base)//2-1
        match=re.fullmatch(fr'AUDIT 7x7 stock=5 target=P2 turns={d} sign=1 total=(\d+) prefix=([\d,]+)',lines[0])
        check(match,f,lines[0])
        path=tuple(decode(int(t),2) for t in match[2].strip(',').split(','))
        check(path[:-2]==tuple(base))
        pos=play(path)
        legal=dict(pos.legal())
        check(len(legal)==int(match[1]))
        local=set()
        for line in lines[1:]:
            if line.startswith('COVERED '):
                check(line.startswith(f'COVERED {len(local)}/{len(legal)} missing='));continue
            m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',line)
            check(m,line)
            j=decode(int(m[1]),2)
            check(j in legal and j not in local and int(m[3])==len(legal)-1-len(local))
            local.add(j)
            if int(m[4])>=0:replay(7,7,5,2,[*path,j,decode(int(m[4]),2)],complete=False)
            seen.add(legal[j].normal())
    table=defaultdict(list)
    for path,key in histories.items():table[key].append(path)
    unknown={key:paths for key,paths in table.items() if key not in seen}
    covered=[m for m in firsts if all(t in seen for p,t in histories.items() if p[-3]==m)]
    print(f'P2 by ply {target}, prefix {case.prefix or "empty"}. {len(planned)} direct first choices, {len(covered)} after matching equal boards.')
    print('Every continuation',len(histories),'distinct up to reflection',len(table),'covered',len(table)-len(unknown),'open',len(unknown))
    print('Initial known canonical states',start,'additional',len(seen&table.keys())-start)
    for typ in range(3):
        which=lambda p:(p[-3] in WALLS)+(p[-1] in WALLS)==typ
        total=sum(which(p) for p in histories)
        if not total:continue
        direct=sum(which(p) and p[-3] in planned for p in histories)
        complete=sum(which(p) and key in seen for p,key in histories.items())
        missing=sum(any(which(p) for p in paths) for key,paths in unknown.items())
        print(typ,'P1 walls.',total,'legal sequences,',direct,'direct,',complete-direct,'by matching or additional checks,',total-complete,'uncovered,',missing,'distinct open positions.')
    print('Uncovered first choices', ' '.join(sorted(set(firsts)-set(covered))) or 'none')
    return unknown

def groups(unknown):
    # A greedy cover keeps cases with the same prefix together. It changes
    # only how the work is divided, never the truth of a claim.
    buckets=defaultdict(dict)
    for key,paths in unknown.items():
        for path in paths:buckets[path[:-1]][key]=path[-1]
    result=[]
    left=set(unknown)
    while left:
        best=max(sorted(buckets),key=lambda path:len(buckets[path].keys()&left))
        residual=buckets[best].keys()&left
        check(residual)
        result.append((best,sorted(buckets[best][k] for k in residual)))
        left-=residual
    return result

def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--audit',action='store_true')
    args.add_argument('--target',type=int,choices=(54,60))
    args.add_argument('--queue',type=Path)
    opt=args.parse_args()
    rows=[]
    for case in cases[:2]:
        if opt.target and case.deadline!=opt.target:continue
        pending=order(case,verify=opt.audit)
        for n in (2,1,0):
            chosen={k:hist for k,hist in pending.items() if sum(t in WALLS for t in (hist[0][-3],hist[0][-1]))==n}
            parts=groups(chosen)
            check(sum(len(q) for _,q in parts)==len(chosen))
            for path,actions in parts:
                rows.append([case.deadline,n,' '.join(path),' '.join(actions),len(actions)])
    if opt.queue:
        with opt.queue.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('target_ply P1_walls prefix P1_next count'.split());w.writerows(rows)

if __name__=='__main__':main()
