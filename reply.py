#!/usr/bin/env python3
"""Check an 18-decision P1 policy for the restricted reply game in REPLY.md."""
from collections import Counter
from functools import lru_cache

from race import distance, initial, moves, point


def plan():
    # Keyed by complete move history up to a P1 turn. Off this small
    # tree P1 never plays another wall. P2 then has to do the same.
    table={}
    def follow(sequence):
        seq=tuple(sequence.split())
        assert len(seq)%2
        for ply in range(0,len(seq),2):
            assert table.setdefault(seq[:ply],seq[ply])==seq[ply]
    main='e2 e8 e3 e7 e4 e6 d3h '
    follow(main+'d4h f4 f6 f5 f4 f3h')
    follow(main+'d5h e5 f6 e4h')
    for rank in [6,7,8]:
        follow(main+f'd{rank}h e5 e4 e6 f4 f3h')
    assert len(table)==18
    return table


def walls(board,seen,pos):
    for a in range(8):
        for b in range(8):
            if (a,b) in seen:
                continue
            start=a+9*b
            for sign,offset,step in [('h',1,9),('v',9,1)]:
                edges=[(u,u+step) for u in (start,start+offset)]
                if any(v not in board[u] for u,v in edges):
                    continue
                new=board.copy()
                for u,v in edges:
                    new[u]=board[u]-{v}
                    new[v]=board[v]-{u}
                if pos[0] in distance(new,0) and pos[1] in distance(new,1):
                    yield point(start)+sign,(new,seen|{(a,b)})


def pawn_win(board,position,plies):
    """Finite minimax with no wall moves. Terminals depend only on ranks."""
    d=[distance(board,side) for side in range(2)]
    @lru_cache(None)
    def test(state,left):
        x,y,t=state
        if d[0][x]==0:return True
        if d[1][y]==0 or left==0:return False
        successors=sorted(moves(board,state).values(),key=lambda z:d[t][z[t]])
        assert successors
        return (all if t else any)(test(z,left-1) for z in successors)
    if not test(position,plies):
        return None
    while plies>1 and test(position,plies-2):
        plies-=2
    return plies


def check():
    policy=plan()
    called=set()
    counts=Counter()
    witness=None
    def visit(seq,board,seen,state):
        nonlocal witness
        x,y,t=state
        assert t==0 and len(seq)%2==0 and x<72 and y>=9
        if seq not in policy:
            time=pawn_win(board,state,23-len(seq))
            assert time is not None,seq
            counts['races']+=1
            if len(seq)+time==23 and witness is None:
                witness=seq
            return len(seq)+time
        called.add(seq)
        act=policy[seq]
        if len(act)==3:
            assert sum(len(m)==3 for m in seq[::2])<2
            board,seen=dict(walls(board,seen,state))[act]
            state=x,y,1
        else:
            state=moves(board,state)[act]
        assert state[0]<72
        results=[]
        for move,next_state in moves(board,state).items():
            counts['pawn']+=1
            results.append(visit(seq+(act,move),board,seen,next_state))
        if len(act)==3:
            for move,(new,slots) in walls(board,seen,state):
                counts['wall']+=1
                results.append(visit(seq+(act,move),new,slots,(x,y,0)))
        return max(results)
    cap=visit((),initial(),set(),(4,76,0))
    assert cap==23 and set(policy)==called
    assert counts=={'pawn':62,'wall':708,'races':753}
    print('All',len(called),'decisions checked.')
    print('The checks included',counts['pawn'],'pawn moves and',counts['wall'],'walls.')
    print('P1 wins all',counts['races'],'pawn races by ply',cap,'including the opening.')
    print('One line reaching the bound begins with',*witness)
    print('This assumes P2 never plays a wall immediately after a P1 pawn move.')


if __name__=='__main__':
    check()
