#!/usr/bin/env python3
"""Check a contact test for wall-free play and a counterexample to path separation."""
from collections import Counter, deque
from random import Random
from race import HISTORY, locate, moves, distance, exact, point, show
from replay import replay
from halfrace import sample, EXAMPLE, DIAGONAL

WALLS = ('a2v g3v e1h f1v a5h h4h b7h b3h c8h g6v '
         'f6v a8h e7h g8h e2v b6h e4h a4v a7v h2h').split()
CASES = (
    ('d1 e8 e1 e7 e2 e6 e3 e5 e4 d5 e5 f5', (40,41,0), 11),
    ('e2 e8 e3 e7 e4 e6 e5 d6 e6 f6 e5', (40,50,1), 12),
    ('f1 e8 f2 e7 f3 e6 f4 e5 f5 g5 f6 f5', (50,41,0), 11))
INF=1000

def from_square(board,y):
    todo=deque([y])
    a={y:0}
    while todo:
        z=todo.popleft()
        for u in board[z]:
            if u not in a:
                a[u]=a[z]+1
                todo.append(u)
    return a


def geodesics(board,d):
    """Union of vertices in all shortest paths, as one bitmask per start."""
    on={}
    for x in sorted(d,key=d.get):
        mask=1<<x
        for z in board[x]:
            if d[z]<d[x]:
                mask |= on[z]
        on[x]=mask
    return on


def jumps(board,x,z):
    # From x, over z.
    u=2*z-x
    return {u} if u in board[z] else board[z]-{x}


def local_tests(board,d,b):
    # At z with k edges left, can a last interaction here lead to an
    # opponent finish? Consider every incoming edge of a shortest path.
    order=[]
    for z in sorted(d,key=d.get):
        k=d[z]
        if not k:continue
        nexts=[n for n in board[z] if d[n]==k-1]
        previous=[n for n in board[z] if d[n]==k+1]
        on_path=any(b.get(v,INF)<=k-1 for x in board[z] if 0<b.get(x,INF)<INF
                    for v in jumps(board,x,z))
        # If z itself is the opponent's goal, they can't be standing
        # on z at a nonterminal turn. A jump over z is still possible.
        tests=[]
        for x in previous:
            u=2*z-x
            options=[]
            for n in nexts:
                risk=on_path
                if b.get(z,INF)>0:
                    if u!=n and u in board[z]:
                        if d[u]!=0:
                            risk |= b.get(z,INF)<=k+1 or any(b.get(v,INF)<=k for v in jumps(board,z,u))
                    else:
                        risk |= b.get(z,INF)<=k-1
                options.append((n,risk))
            tests.append((x,options))
        order.append((z,k,on_path,nexts,tests))
    return order


def capacities(order,a):
    # Work backwards on the shortest-path DAG. For each incoming edge
    # maximize the smallest a(z)+d(z) at any vulnerable point on a path.
    via={}
    start={}
    for z,k,risk,nexts,tests in order:
        level=a.get(z,INF)+k
        value=max(via.get((z,n),INF) for n in nexts)
        start[z]=min(level,value) if risk else value
        for x,options in tests:
            best=0
            for n,bad in options:
                end=via.get((z,n),INF)
                best=max(best,min(level,end) if bad else end)
            via[x,z]=best
    return start


def examples():
    for opening,state,plies in CASES:
        history=opening.split()+WALLS
        board,key=locate(history)
        assert state==key
        d,won,rank=exact(board)
        print('After',*history)
        for t in (0,1):
            on=geodesics(board,d[t])[key[t]]
            print('P'+str(1+t),'shortest-path squares',*[point(i) for i in board if (on>>i)&1])
            if not t:first=on
            else:assert not on&first
        assert won[key]==0 and rank[key]==plies
        assert d[0][key[0]]==6 and d[1][key[1]]==5+int(key[2])
        good=[m for m,k in moves(board,key).items() if won.get(k)==0]
        if not key[2]:assert good==['g5']
        else:assert good==['f5','e6','f7']
        path=show(board,key,d,won,rank)
        assert replay(9,9,10,1,history+path)==(20,2)
        print('Checked replay of',len(history+path),'plies.')


def check(board,stats):
    distances,won,rank=exact(board)
    masks=[geodesics(board,d) for d in distances]
    for side in (0,1):
        d,b=distances[side],distances[1-side]
        order=local_tests(board,d,b)
        for y,o in b.items():
            if not o:continue
            cap=capacities(order,from_square(board,y))
            for x,r in d.items():
                if not r or x==y or r>o:continue
                for s in range(1+int(o>r)):
                    t=side^s
                    key=(y,x,t) if side else (x,y,t)
                    stats['all']+=1
                    h=int((x+y)%2!=s)
                    disjoint=not (masks[side][x]&masks[1-side][y])
                    correct=won.get(key)==side
                    stats['disjoint']+=disjoint
                    stats['disjoint_errors']+=disjoint and not correct
                    stats['wrong']+=not correct
                    stats['drawn']+=key not in won
                    stats['long']+=r>4
                    if cap[x]<=r+s-h:continue
                    stats['covered']+=1
                    stats['covered_long']+=r>4
                    stats['covered_disjoint']+=disjoint
                    stats['covered_close']+=o<=r+s+2 and r>4
                    stats['covered_tied']+=r==o
                    assert correct and rank[key]<=4*r-1+s,(key,r,o,s,cap[x],won.get(key),rank.get(key))


def main():
    examples()
    rng=Random(2220)
    stats=Counter()
    for history in [EXAMPLE,HISTORY]:
        check(locate(history)[0],stats)
    for _ in range(126):check(sample(rng),stats)
    print('128 layouts,',stats['all'],'legal nonterminal positions,',stats['drawn'],'drawn.')
    print('Naive race verdict wrong',stats['wrong'],'times, including',stats['disjoint_errors'],
          'of',stats['disjoint'],'with disjoint shortest paths.')
    print('Contact test decided',stats['covered'],'including',stats['covered_tied'],'ties and',
          stats['covered_disjoint'],'with disjoint shortest paths.')
    print('With both distances above four, decided',stats['covered_long'],'of',stats['long'],
          'including',stats['covered_close'],'beyond both earlier criteria.')
    assert stats['all']==1210326
    print('PASS every covered outcome and time bound agrees with retrograde play.')


if __name__=='__main__':main()
