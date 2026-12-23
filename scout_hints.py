#!/usr/bin/env python3
"""Rank potential 7×7 delaying moves after each legal reply. Produces guidance only."""
import argparse, csv
from pathlib import Path
import subprocess as sp
from strategy_hints import check, Position, replay, finish_now
from seven_order import CELLS, ADJ, blocked, edge

def distance(s,p):
    z=CELLS[s.pawns[p]];seen={z};queue=[(z,0)]
    denied=blocked(s.walls)
    for z,d in queue:
        if z[1]==6*(1-p):return d
        for v in ADJ[z]:
            if v not in seen and edge(v,z) not in denied:
                seen.add(v);queue.append((v,d+1))
    raise ValueError(s)

def rank(path,engine,depth,mask):
    s=Position(stock=(10,10))
    for m in path:
        s=s.apply(m);check(s,path)
    check(not finish_now(s) and depth<=s.stock[1-s.who])
    target=s.who+1
    replay(7,7,10,target,path,complete=False)
    cases={' '.join([str(target),*path,m]):q for m,q in s.legal()}
    process=sp.run([engine,str(depth),str(mask),'1'],text=True,input='\n'.join(cases)+'\n',
                   capture_output=True,check=True)
    records={}
    for line in process.stdout.splitlines():
        if line.startswith('from '):
            key=line[5:].split(' d=')[0]
            check(key in cases and key not in records)
            records[key]=[]
        else:
            score,move=line.split()
            delay,immediate=map(int,score.split('/'))
            q=cases[key];child=q.apply(move)
            check(child and distance(child,s.who)==immediate)
            records[key].append((delay,immediate,-distance(child,1-s.who),move))
    check(list(records)==list(cases))
    for key,rows in records.items():
        check(rows and len(set(t[0] for t in rows))==1)
        delay,immediate,own,action=max(rows)
        move=key.split()[-1]
        history=(*path,move,action)
        replay(7,7,10,target,history,complete=False)
        yield [' '.join(history),delay,immediate,-own,len(rows),' '.join(r[-1] for r in sorted(rows,reverse=True))]

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--engine',type=Path,default=Path('build/scout'))
    a.add_argument('--depth',type=int,choices=range(1,6),default=4)
    a.add_argument('--mask',type=int,choices=range(4),default=1)
    a.add_argument('--csv',type=Path)
    a.add_argument('history',nargs='*')
    opt=a.parse_args()
    rows=list(rank(opt.history,opt.engine,opt.depth,opt.mask))
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('history score immediate defender_distance ties best'.split())
            w.writerows(rows)
    for r in rows:print(r[0])
