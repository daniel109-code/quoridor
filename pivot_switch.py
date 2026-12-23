#!/usr/bin/env python3
"""Check how P1's eleventh move changes the outcome after f4v."""
import argparse,csv
from pathlib import Path
from types import SimpleNamespace
from seven_order import check,play
from reply_tree import Plan
from replay import replay

BASE='d2 d6 d3 d5 b2h c5h e3 d4 e4'.split()

def verify(opt):
    cases=[(63,'pivot-returns',[('f4v f5h',62),('e4v a5v',61)]),
           (64,'pivot-e5-alt',[('f4v e5 e5h',60),('e5h f4 d3',65)])]
    results=[]
    n=0
    for d,tag,positions in cases:
        plan=Plan(SimpleNamespace(stock=5,deadline=d,deny=False,engine=opt.engine,verify=opt.verify,draft=False,audit=True))
        plan.load(tag)
        n+=plan.work
        for seq,expected in positions:
            history=tuple([*BASE,*seq.split()])
            # The eighth and tenth moves are both by P2. Check both orders
            # even if only one of them is used in the search.
            alt=list(history)
            alt[7],alt[9]=alt[9],alt[7]
            replay(7,7,5,plan.side+1,alt,complete=False)
            check(play(history)==play(alt))
            check(len(list(play(history).legal()))==expected)
            check(plan.root(history))
            results.append([' '.join(history),' '.join(alt),1+plan.side,d,expected,tag])
        check(not plan.gaps and plan.stats['proof']==sum(x[1] for x in positions))
    print('ACCEPT after',*BASE,'f4v, P1 wins via f5h by ply 63. After e5, P2 wins via e5h by ply 64.')
    print('After',*BASE,'e4v, P1 wins by ply 63 via a5v. After e5h f4, P2 wins via d3 by ply 64.')
    print(sum(r[4] for r in results),'replies accounted for.',n,'records checked.')
    return results

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    a.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    a.add_argument('--csv',type=Path)
    opt=a.parse_args()
    rows=verify(opt)
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['position','equivalent_line','winner','win_by','legal_replies','recipe'])
            w.writerows(rows)
