#!/usr/bin/env python3
"""Check that longer evidence cannot leak into a shorter strategy."""
import argparse
from pathlib import Path
from side_plan import Evidence
from fixed_plan import Fixed
from seven_order import check,play
from three_plan import reflect
from outside64 import prefix
from order_gate import finish_now

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    a.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    opt=a.parse_args()
    facts=Evidence()
    facts.recipes([Path('recipes/outside-b3-64-upper')],opt.engine,opt.verify)
    facts.index()
    checks=0
    line=tuple(prefix.split())
    for d in [60,62,64,66,180]:
        for path in [line,reflect(line)]:
            v=Fixed(facts,[],1,True,d)
            q=play(path)
            check(v.verify(path,q)==(d>=64))
            ref=facts.by_state[q]
            check(ref.turns==26 and bool(ref.action))
            child=q.apply(ref.action)
            check(facts.by_state[child].turns==25)
            check(not finish_now(child))
            for m,t in child.legal():
                plan=Fixed(facts,[],1,True,d)
                check(plan.verify((*path,ref.action,m),t)==(d>=64 or bool(finish_now(t))))
                checks+=1
            checks+=1
    for bad in [-2,0,1,63,181,182]:
        try:Fixed(facts,[],1,True,bad)
        except ValueError:pass
        else:raise ValueError(bad)
    print('Passed',checks,'deadline, reflection and continuation checks. Rejected six invalid horizons.')
if __name__=='__main__':main()
