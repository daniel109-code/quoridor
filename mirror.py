#!/usr/bin/env python3
"""Check a short P1 win against a specific family of P2 strategies."""
from collections import Counter
from functools import lru_cache
from race import point, moves, locate, exact


def images(name):
    x,y,z = name
    other = chr(ord('h') - (ord(x)-ord('a')))
    high = str(9-int(y))
    return {x+high+z,other+y+z,other+high+z}


def answers(seq, wall):
    # A reply is only allowed when both placements are legal.
    locate(seq + (wall,), require_empty=False)
    for reply in sorted(images(wall)):
        try:
            locate(seq+(wall,reply),require_empty=False)
        except (KeyError,AssertionError):
            continue
        yield reply


@lru_cache(None)
def race_on(walls):
    b,_=locate(walls,require_empty=False)
    return exact(b)[1:]


def demonstrate():
    opening='d2v'
    cases=0
    worst=0
    print('Opening',opening)
    for first in answers((),opening):
        count=Counter()
        boards=opening,first
        graph,initial=locate(boards,require_empty=False)
        assert initial==(4,76,0)
        if first=='e7v':
            trigger=(22,58,0)
            wall='e2h'
        else:
            trigger=(49,22,0)
            wall='e1h' if first=='d7v' else 'd1h'
        print('P2 plays',first,'  P1 uses',wall,'at',point(trigger[0]),point(trigger[1]))
        verified={}

        def solve(seq,state):
            if state in verified:
                return verified[state]
            x,y,t=state
            assert y//9!=0,seq
            if x//9==8:
                return 0
            choices=moves(graph,state)
            assert choices
            if state==trigger:
                times=[]
                for second in answers(seq,wall):
                    key=boards+(wall,second)
                    lastg,new=locate(seq+(wall,second),require_empty=False)
                    assert new==state and lastg==locate(key,require_empty=False)[0]
                    winners,rank=race_on(key)
                    assert winners.get(state)==0
                    times.append(2+rank[state])
                    print('  After',second,'P1 wins the pawn race in',rank[state],'plies.')
                    count['last']+=1
                assert times
                result=max(times)
            elif t==0:
                # Take a win immediately. Otherwise advance up the e-file.
                forward=point(x+9)
                name=next((m for m,p in choices.items() if p[0]//9==8),forward)
                assert name in choices,(seq,name)
                result=1+solve(seq+(name,),choices[name])
                count['first']+=1
            else:
                result=1+max(solve(seq+(name,),next_state)
                             for name,next_state in choices.items())
                count['second']+=1
                count['replies']+=len(choices)
            verified[state]=result
            return result
        plies=2+solve(boards,initial)
        print('  Total at most',plies,'plies,',count['replies'],'pawn replies checked before the final races.')
        assert plies==21
        worst=max(worst,plies)
        cases+=count['last']
    assert worst==21 and cases==5
    print('P1 wins by ply',worst,'against every strategy in this family.')


if __name__=='__main__':
    demonstrate()
