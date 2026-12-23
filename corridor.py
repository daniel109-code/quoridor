#!/usr/bin/env python3
"""Check the protected-path test against the reachable graph of small games."""
from collections import Counter, deque
from functools import lru_cache

from race import locate, moves, distance
from validate import solve


def example():
    # In the standard position both players start with ten walls.
    history = """e2 f9 e3 g9 e4 h9 e5 i9 e6 h9
                 d6v i9 e6v h9 d8v i9 e8v h9 d5h i9""".split()
    board, start = locate(history, False)
    f = lambda rank: 4 + 9 * (rank-1)
    assert start == (f(6),80,0)
    assert distance(board,0)[f(6)] == 3 and distance(board,1)[80] == 8
    for rank in [6,7,8]:
        assert f(rank+1) in board[f(rank)]
        # d6v,e6v,d8v,e8v exclude the cuts at ranks 6 and 8.
        for file in 'de':
            if rank != 7:
                assert file+str(rank)+'v' in history
                continue
            # At rank 7 both walls meet the geometry restrictions.
            c = ord(file)-97
            assert file+'7v' not in history
            test = {i: set(a) for i,a in board.items()}
            for i in [c+54,c+55]:
                test[i].remove(i+9)
                test[i+9].remove(i)
            assert f(7) not in distance(test,0)
            assert 80 in distance(test,1)
    print('9x9 tunnel after 20 plies. P1 has five walls left, P2 has ten.')
    print('P1 distance 3, P2 distance 8. Both d7h and e7h disconnect P1.')

    # Enumerate both complete turns of P2 replies. Crossing is
    # excluded by the anchor and overlap by the two graph edges.
    def replies(b,pos,past):
        x,y,t=pos
        assert t==1
        used={move[:2] for move in past if len(move)==3}
        for c,file in enumerate('abcdefgh'):
            for row in range(8):
                anchor=file+str(row+1)
                if anchor in used:continue
                for orient,offset,step in [('h',9,1),('v',1,9)]:
                    a=c+9*row
                    edges=[(a,a+offset),(a+step,a+step+offset)]
                    if not all(j in b[i] for i,j in edges):continue
                    new=b.copy()
                    for i,j in edges:
                        new[i]=new[i]-{j}
                        new[j]=new[j]-{i}
                    if x in distance(new,0) and y in distance(new,1):
                        yield anchor+orient,new,(x,y,0)
    counts = Counter()

    def play(b, pos, history, rank):
        x,y,t = pos
        assert t==0 and x==f(rank-1)
        key = 'e'+str(rank)
        pawn = moves(b,pos)
        assert not any(state[0]//9==8 for state in pawn.values()) or rank==9
        next_state = pawn[key]
        if rank==9:
            assert next_state[0]//9==8
            counts['wins'] += 1
            return
        names = moves(b,next_state)
        for name,state in names.items():
            assert state[1]//9>0
            counts['pawn'] += 1
            play(b,state,history+[key,name],rank+1)
        for wall,new_board,new_state in replies(b,next_state,history):
            after = history+[key,wall]
            if rank==7: assert wall not in ['d7h','e7h']
            counts['wall'] += 1
            play(new_board,new_state,after,rank+1)
    play(board,start,history,7)
    assert counts['wins']>0 and counts['wall']>0 and counts['pawn']>0
    print('After e7, e8, e9 against all replies, checked',
          counts['pawn'],'pawn moves and',counts['wall'],'walls, ending in',
          counts['wins'],'wins.')


def check(w,h,k):
    states,_,_,status,dist,layout = solve(w,h,k,k)
    tally = Counter(states=len(states))
    @lru_cache(None)
    def maps(placed,t):
        choices,board,reach = layout(placed)
        q = deque(p for p in board if p[1]==(0 if t else h-1))
        d = dict.fromkeys(q,0)
        while q:
            p = q.popleft()
            for a in board[p]:
                if a not in d:
                    d[a] = d[p]+1
                    q.append(a)
        assert set(d) == reach[t]
        return d
    @lru_cache(None)
    def test(placed,t,x,previous=None,first_free=False):
        # 0 is failure, 1 uses only geometry, 2 uses the path rule.
        choices,board,_ = layout(placed)
        dt = maps(placed,t)
        if not dt[x]:return 1
        if previous is not None:
            straight = tuple(2*i-j for i,j in zip(x,previous))
        best = 0
        for y in board[x]:
            if dt[y]+1 != dt[x]:continue
            if previous is not None and straight!=y and straight in board[x]:
                continue
            child = test(placed,t,y,x)
            if not child:continue
            if not first_free:
                for wall in choices:
                    _,new,reach = layout(placed|{wall})
                    if y in new[x]:continue
                    if x in reach[t]:
                        child=0
                        break
                    child=2
            best = max(best,child)
        return best
    for j,state in enumerate(states):
        x,y,a,b,turn,placed = state
        if x[1]==h-1 or not y[1]:continue
        for t in (0,1):
            runner,other,walls = (x,y,b) if t==0 else (y,x,a)
            if not walls:continue
            r = maps(placed,t)[runner]
            o = maps(placed,1-t)[other]
            s = (turn!=t)
            if o<=r+s:continue
            kind = test(placed,t,runner,first_free=not s)
            if not kind:continue
            assert status[j]==(1 if not s else -1), state
            assert dist[j]<=2*(r+walls+1)-1+s, state
            tally['won'] += 1
            tally['first' if not s else 'second'] += 1
            if kind==2: tally['path'] += 1
            if r>=2:tally['long'] += 1
    test.cache_clear()
    maps.cache_clear()
    layout.cache_clear()
    return tally


def graphs():
    total=Counter()
    for w,h,m in [(2,4,3),(2,5,3),(3,4,2),(3,5,1),(4,4,1),(5,5,1)]:
        for k in range(1,m+1):
            tally=check(w,h,k)
            total+=tally
            print(f'{w}x{h}/{k}',dict(tally),flush=True)
    assert total['long'] and total['path'] and total['second']
    print('Total',dict(total))

if __name__=='__main__':
    import sys
    if not __debug__:raise SystemExit('Run with assertions enabled.')
    if '--graphs' not in sys.argv: example()
    if '--example' not in sys.argv: graphs()
