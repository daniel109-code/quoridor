#!/usr/bin/env python3
"""Verify the sharp distance thresholds and the two examples in RACE.md."""
from collections import defaultdict, deque
from heapq import heappush, heappop

# In the example the placement order is immaterial once the pawns
# reach their two specified cells. Every actual placement is checked.
HISTORY = """
e2 e8 e3 e7 e4 e6 e5 e4 d5 e5 d6
f2h a3h d4h b5h e5h e6h h6h c7h e8h g8h
b1v d1v h2v e4v f4v g5v c6v d6v a7v b7v
""".split()


def point(p):
    return chr(97+p%9) + str(1+p//9)


def initial():
    return {i: {j for j in range(81)
                if abs(i%9-j%9)+abs(i//9-j//9)==1} for i in range(81)}


def distance(board, side):
    todo=deque(i for i in board if i//9==8*(1-side))
    dist=dict.fromkeys(todo,0)
    while todo:
        i=todo.popleft()
        for j in board[i]:
            if j not in dist:
                dist[j]=dist[i]+1
                todo.append(j)
    return dist


def moves(board, state):
    x,y,t=state
    u,v=(y,x) if t else (x,y)
    dest=board[u]-{v}
    if v in board[u]:
        z=2*v-u
        dest.update({z} if z in board[v] else board[v]-{u})
    return {point(z): ((x,z,0) if t else (z,y,1)) for z in sorted(dest)}


def locate(history, require_empty=True):
    board=initial()
    pos=(4,76,0)
    walls=[10,10]
    used=set()
    for name in history:
        x,y,t=pos
        if len(name)==2:
            pos=moves(board,pos)[name]
        else:
            assert len(name)==3 and name[2] in 'hv'
            a,b=ord(name[0])-97, int(name[1])-1
            assert 0<=a<8 and 0<=b<8 and (a,b) not in used
            used.add((a,b))
            walls[t]-=1
            assert walls[t]>=0
            for i in range(2):
                u=a+9*b+i*(1 if name[2]=='h' else 9)
                v=u+(9 if name[2]=='h' else 1)
                board[u].remove(v)
                board[v].remove(u)
            pos=(x,y,1-t)
        assert pos[0]//9<8 and pos[1]//9>0
        assert pos[0] in distance(board,0) and pos[1] in distance(board,1)
    if require_empty:assert walls==[0,0]
    return board,pos


def exact(board):
    """Retrograde minimax in literal plies, leaving draws unlabelled."""
    d=[distance(board,t) for t in (0,1)]
    back=defaultdict(list)
    count={}
    rank={}
    won={}
    heap=[]
    for x in d[0]:
        for y in d[1]:
            if x==y or (not d[0][x] and not d[1][y]):
                continue
            for t in (0,1):
                key=x,y,t
                if not d[0][x] or not d[1][y]:
                    won[key]=int(d[0][x]!=0)
                    rank[key]=0
                    heappush(heap,(0,key))
                    continue
                choices=moves(board,key)
                count[key]=len(choices)
                assert count[key]>0
                for new in choices.values():
                    back[new].append(key)
    while heap:
        depth,key=heappop(heap)
        for prev in back[key]:
            if prev in won:
                continue
            count[prev]-=1
            if prev[2]==won[key] or count[prev]==0:
                won[prev]=won[key]
                rank[prev]=depth+1
                heappush(heap,(depth+1,prev))
    return d,won,rank


def show(board,key,d,won,rank):
    x,y,t=key
    print(f'P1 on {point(x)}, P2 on {point(y)}, P{t+1} to move. '
          f'Distances {d[0][x]} and {d[1][y]}.')
    print(f'P{1+won[key]} wins in {rank[key]} plies.')
    for name,next_key in moves(board,key).items():
        if next_key in won:
            print(f'  {name} gives P{1+won[next_key]} in {1+rank[next_key]} plies including the move.')
        else:
            print(f'  {name} draws.')
    path=[]
    while rank[key]:
        move,key=next((m,k) for m,k in moves(board,key).items()
                      if won.get(k)==won[key] and rank[k]+1==rank[key])
        path.append(move)
    print('  One optimal line is',' '.join(path))
    return path


def test_distances(d,won,rank):
    checked=0
    for x,r0 in d[0].items():
        for y,r1 in d[1].items():
            if not r0 or not r1 or x==y:
                continue
            for t in (0,1):
                for runner in (0,1):
                    r,o=(r1,r0) if runner else (r0,r1)
                    s=int(t!=runner)
                    if o>r+s+2:
                        key=x,y,t
                        assert won.get(key)==runner and rank[key]<=4*r-1+s
                        checked+=1
    return checked


def main():
    board,state=locate(HISTORY)
    d,won,rank=exact(board)
    print('Number of positions meeting the sufficient condition',test_distances(d,won,rank))
    assert state==(48,40,1) and (d[0][48],d[1][40])==(8,6)
    assert won[state]==0 and rank[state]==14
    path=show(board,state,d,won,rank)
    assert list(moves(board,state))==['d5']
    other=moves(board,state)['d5']
    assert other==(48,39,0) and (d[0][48],d[1][39])==(8,5)
    assert won[other]==0 and rank[other]==13
    assert path[1:]==show(board,other,d,won,rank)
    assert [m for m,k in moves(board,other).items() if won.get(k)==0]==['c5']
    from replay import replay
    count,jumps=replay(9,9,10,1,HISTORY+path)
    assert count==20
    print(f'Independent replay checked {len(HISTORY)+len(path)} plies including {count} walls and {jumps} jumps.')


if __name__=='__main__':
    main()
