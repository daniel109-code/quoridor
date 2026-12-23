#!/usr/bin/env python3
"""Check the short-distance rule on all legal pawn pairs of sample 9x9 layouts."""
from collections import Counter
import random

from race import HISTORY, locate, moves, distance, exact, initial, point
from replay import replay

EXAMPLE = 'e2 e8 e3 e7 e4 e6 e5'.split() + [
    f'{file}{rank}h' for file in 'acfh' for rank in range(1,6)]


DIAGONAL = 'e2 e8 e3 e7 e4 e6 d4 e5 d5 e4h c4v f6h f7h'.split() + [
    f'{file}{rank}h' for file in 'ah' for rank in range(1,9)]


def short(board, key, d):
    x,y,t=key
    lengths=d[0][x],d[1][y]
    player=t if lengths[t]<=lengths[1-t] else 1-t
    r=lengths[player]
    assert r>0
    if r>4:
        return None
    if r==4 and t!=player:
        a,b=key[t],key[player]
        step=-9 if t==1 else 9
        if (b in board[a] and b+step in board[b] and d[t][b+step]==3
                and (b==a+step or (abs(a-b)==1 and 2*b-a not in board[b]))):
            return t,13,True
    return player,4*r-1+(t!=player),False


def sample(generator):
    """Permute candidate walls and greedily build a reachable full stock layout."""
    board=initial()
    free=set(range(64))
    possible=list(range(128))
    generator.shuffle(possible)
    history=[]
    for i in possible:
        a=i%8+9*((i%64)//8)
        if i%64 not in free:
            continue
        across,along=(1,9) if i<64 else (9,1)
        if a+along not in board[a] or a+across+along not in board[a+across]:
            continue
        for v in (a,a+across):
            board[v].remove(v+along)
            board[v+along].remove(v)
        if 4 not in distance(board,0) or 76 not in distance(board,1):
            for v in (a,a+across):
                board[v].add(v+along)
                board[v+along].add(v)
            continue
        free.remove(i%64)
        history.append(point(a)+('h' if i<64 else 'v'))
        if len(history)==20:
            assert locate(history)[0]==board
            return board
    raise RuntimeError('No full layout')


def check(board, stats):
    d,won,rank=exact(board)
    for x,r0 in d[0].items():
        for y,r1 in d[1].items():
            if not r0 or not r1 or x==y:
                continue
            for t in (0,1):
                key=x,y,t
                stats['all']+=1
                runner=t if (r0,r1)[t]<=(r0,r1)[1-t] else 1-t
                r,o=(r0,r1) if runner==0 else (r1,r0)
                if won.get(key)!=runner or rank[key]>4*r:
                    # If the runner cannot use its path to guarantee the
                    # stated finish, contact is necessary. See HORIZON.md.
                    s=int(runner!=t)
                    improvement=int((x+y)%2!=s)
                    assert d[runner].get(key[1-runner],1000)<=r+s-improvement
                    assert o<=r+s+2-improvement
                    stats['contact']+=1
                prediction=short(board,key,d)
                if prediction is None:
                    continue
                player,limit,jump=prediction
                assert won.get(key)==player and rank[key]<=limit, (key,prediction,won.get(key),rank.get(key))
                stats['covered']+=1
                stats['jumps']+=jump
                stats['diagonal']+=jump and abs(x-y)==1
                stats['ties']+=r0==r1
                stats['by length',min(r0,r1)]+=1
                stats['maximal']=max(stats['maximal'],rank[key])
    return d,won,rank


def main():
    stats=Counter()
    board,key=locate(EXAMPLE)
    d,won,rank=check(board,stats)
    assert short(board,key,d)==(1,13,True)
    assert (d[0][key[0]],d[1][key[1]])==(4,5)
    assert rank[key]==7
    options=[m for m,k in moves(board,key).items() if won.get(k)==1]
    assert options==['e4']
    finish='e4 e6 e3 e7 e2 e8 e1'.split()
    assert replay(9,9,10,2,EXAMPLE+finish)==(20,1)
    print('Example after',*EXAMPLE)
    print('Only winning reply',options[0],'P2 in',rank[key],'plies')
    print('Independent replay checked',len(EXAMPLE+finish),'plies')
    board,key=locate(DIAGONAL)
    d,won,rank=exact(board)
    assert short(board,key,d)==(1,13,True) and rank[key]==7
    assert (d[0][key[0]],d[1][key[1]])==(4,5)
    assert [m for m,k in moves(board,key).items() if won.get(k)==1]==['d4']
    finish='d4 d6 d3 d7 d2 d8 d1'.split()
    assert replay(9,9,10,2,DIAGONAL+finish)==(20,1)
    print('Diagonal example after',*DIAGONAL)
    print('Only winning reply d4. P2 in 7 plies. Independent replay checked',len(DIAGONAL+finish),'plies.')
    check(locate(HISTORY)[0],stats)
    rng=random.Random(2220)
    for _ in range(126):
        check(sample(rng),stats)
    print('128 layouts of 20 walls',stats['all'],'legal nonterminal positions')
    print('Checked both first-contact inequalities on',stats['contact'],'cases')
    print('Covered by theorem',stats['covered'],'including',stats['ties'],'ties and',
          stats['jumps'],'jump exceptions including',stats['diagonal'],'diagonal')
    print('Cases by shorter distance from 1 through 4',*[stats['by length',r] for r in range(1,5)])
    print('Largest observed exact distance',stats['maximal'],'plies')
    print('PASS all covered outcomes and time bounds agree with exact retrograde play')


if __name__=='__main__':
    main()
