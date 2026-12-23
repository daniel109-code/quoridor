"""Independently check the short two-wall race on 9×9 by enumerating every reply."""
from functools import lru_cache
from collections import Counter
from reserve import board,follow,next_states,name,sq
from replay import replay

history=('a1h f9 h1h e9 e2 d9 e3 d8 e4 d7 e5 d6 e6 d5 '
         'a2h h2h a3h h3h a4h h4h a5h h5h a6h h6h '
         'b1v g1v b3v g3v b5v g5v').split()


def solve():
    pos=follow(history)
    assert pos[:5]==(sq('e6'),sq('d5'),0,2,0)
    print('9x9 after',len(history),'plies. P1 at e6 with no stock. P2 at d5 with two walls.')
    counts=Counter()
    @lru_cache(None)
    def play(s):
        x,y,a,b,t,k=s
        if x>=72:return Counter({(0,2-b):1}),[]
        if y<9:raise ValueError('lost')
        kids=dict(next_states(s))
        assert kids
        if t:
            out=Counter()
            example=None
            counts['decisions']+=1
            for move,z in kids.items():
                counts['replies']+=1
                if len(move)==2 and z[1] not in board(k)[0][y]:raise ValueError('jump')
                result,line=play(z)
                out.update(result)
                if example is None or len(example)<1+len(line):example=[move]+line
            return out,example
        adj,X,Y=board(k)
        best=min(adj[x],key=lambda q:(X[q],-(q//9),q))
        assert best!=y and name(best) in kids
        result,line=play(kids[name(best)])
        return Counter({(time+1,walls):n for (time,walls),n in result.items()}),[name(best)]+line
    dist,line=play(pos)
    print('Outcomes by P1 turns and walls used by P2',dict(sorted(dist.items())))
    print('Worst line',' '.join(line))
    replay(9,9,10,1,history+line)
    print(sum(dist.values()),'histories,',counts['replies'],'replies from',counts['decisions'],'distinct P2 decisions.')
    print('All replies covered. No jump occurred.')
    assert max(n-t for n,t in dist)==4
    assert max(n for n,t in dist)==6
if __name__=='__main__':solve()
