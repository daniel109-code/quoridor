#!/usr/bin/env python3
"""Check two examples of saving one turn despite a defender's last wall."""
from functools import lru_cache
from collections import Counter
import csv
from pathlib import Path
from argparse import ArgumentParser

from replay import replay

local='d4v e4h e5v c6h f6h d7v e7v c8h f8h'.split()
remote='a1h a2h a3h a4h a5h a6h a7h a8h h1h h2h'.split()
walls=local+remote
walk1='d1 f9 d2 e9 d3 e8 d4 e7 d5 e6 d6 e5'.split()
walk2='d1 f9 c1 e9 c2 f9 c3 e9 c4 e8 c5 e7 c6 e6 d4v e5'.split()
first=walk1+walls
second=walk2+walls[1:]
cells=set(range(81))
allwalls={chr(97+c)+str(r+1)+t:(9*r+c,t) for c in range(8) for r in range(8) for t in 'hv'}


def sq(s):return ord(s[0])-97+9*(int(s[1])-1)
def name(x):return chr(97+x%9)+str(1+x//9)


def wave(graph,initial):
    dist={v:0 for v in initial}
    todo=list(initial)
    for u in todo:
        for v in graph[u]:
            if v not in dist:
                todo.append(v)
                dist[v]=dist[u]+1
    return dist


@lru_cache(None)
def board(layout):
    if len(set(w[:-1] for w in layout))!=len(layout):return None
    adj=[{v for v in cells if abs(z%9-v%9)+abs(z//9-v//9)==1} for z in range(81)]
    for w in layout:
        p,o=allwalls[w]
        step,other=(9,1) if o=='h' else (1,9)
        for u in (p,p+other):
            if u+step not in adj[u]:return None
            adj[u].remove(u+step)
            adj[u+step].remove(u)
    return adj,wave(adj,range(72,81)),wave(adj,range(9))


def next_states(s):
    x,y,a,b,turn,key=s
    adj,X,Y=board(key)
    assert x in X and y in Y
    if not X[x] or not Y[y]:return
    p,q=(y,x) if turn else (x,y)
    moves=adj[p]-{q}
    if q in adj[p]:
        landing=2*q-p
        moves|={landing} if landing in adj[q] else adj[q]-{p}
    assert moves
    for z in sorted(moves):
        yield name(z),(x if turn else z,z if turn else y,a,b,1-turn,key)
    if a or b:
        if not (b if turn else a):return
        for w in sorted(allwalls.keys()-key):
            next_key=key|{w}
            t=board(next_key)
            if t and x in t[1] and y in t[2]:
                yield w,(x,y,a-1+turn,b-turn,1-turn,next_key)


def follow(moves):
    replay(9,9,10,1,moves,complete=False)
    s=4,76,10,10,0,frozenset()
    for m in moves:
        if m not in allwalls:
            assert m in dict((a,c) for a,c in next_states((*s[:2],0,0,*s[4:])) if len(a)==2)
            x,y,a,b,t,k=s
            s=x if t else sq(m),sq(m) if t else y,a,b,1-t,k
        else:
            x,y,a,b,t,k=s
            s=x,y,a-1+t,b-t,1-t,k|{m}
            adj,X,Y=board(s[-1]);assert x in X and y in Y
    return s


@lru_cache(None)
def wins(s,turns):
    x,y,a,b,t,key=s
    if x>=72:return True
    if y<9 or turns<1:return False
    return (all if t else any)(wins(c,turns-1+t) for m,c in next_states(s))


def example(s):
    cur=s
    moves=[]
    while cur[0]<72:
        x,y,a,b,t,key=cur
        kids=dict(next_states(cur))
        if not t:
            z=next((m for m in ['e9','d9','f9','e8','e7','e6','d6'] if m in kids),None)
            assert z
        elif b and 'b1h' in kids:z='b1h'
        elif b:z=next(k for k in kids if k in allwalls)
        else:z=max(kids,key=lambda m:sq(m))
        moves.append(z)
        cur=kids[z]
        assert len(moves)<=10
    return moves


def main(csv_path):
    s=follow(first)
    t=follow(second)
    assert s==(sq('d6'),sq('e5'),0,1,1,frozenset(walls))
    assert t==(sq('c6'),sq('e5'),0,1,0,s[-1])
    assert dict(next_states(t))['d6']==s
    adj,X,Y=board(s[-1])
    assert adj[s[1]]=={sq('e6')}
    assert wave(adj,[t[0]])[t[1]]==3 and wave(adj,[s[0]])[s[1]]==2
    assert (X[t[0]],X[s[0]])==(5,4)
    for pos,line in [(s,first),(t,second)]:
        d=X[pos[0]]
        assert wins(pos,d-1) and not wins(pos,d-2)
        followup=example(pos)
        assert len(followup)==2*(d-1)-1+pos[4]
        replay(9,9,10,1,line+followup)
        print(' '.join(line))
        print(f'{name(pos[0])} vs {name(pos[1])} P{1+pos[4]} moves first. P1 distance {d}, forces {d-1} own turns in {len(followup)} plies.')
        print('One finish',*followup)
    assert [m for m,c in next_states(t) if wins(c,3)]==['d6']
    replies=Counter()
    table=[]
    for m,c in next_states(s):
        best=[p for p,u in next_states(c) if wins(u,2)]
        assert best
        if m=='e6':
            assert 'e7' in best
            chosen='e7'
        else:
            assert m in allwalls and 'e6' in best
            chosen='e6'
            forced=dict(next_states(dict(next_states(c))[chosen]))
            assert list(forced)==['e7']
            assert 'e8' in dict(next_states(forced['e7']))
        replies[chosen]+=1
        table.append((m,chosen,' '.join(best)))
    print('All replies after d6',len(table),'answers',dict(replies))
    if csv_path:
        with csv_path.open('w',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(('P2_move','P1_answer','all_fastest_or_faster'))
            writer.writerows(table)
    print(wins.cache_info().currsize,'bounded minimax subproblems checked.')


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--csv',type=Path)
    opt=ap.parse_args()
    main(opt.csv)
