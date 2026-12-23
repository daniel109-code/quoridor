#!/usr/bin/env python3
"""Check all 40 choices on turn nine of the ten-wall f5h line."""
import argparse,csv,json
from pathlib import Path
from types import SimpleNamespace
from collections import Counter
import replay_set
from breakthrough import BASE, WIN, actions, run, check
from branches import inventory, Branch, tiny
from order_gate import finish_now
from replay import replay

PREFIX=BASE.rsplit(' ',1)[0]
PART='7-7-10-38.f5h-break'
SAFE='7-7-10-38.f5h-resist-f2v'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=Path('build'))
    parser.add_argument('--csv',type=Path)
    opt=parser.parse_args()
    folder=opt.folder
    line=tuple(PREFIX.split())
    legal=actions(line)
    fast=Branch(PART,PREFIX,'',True,tiny.replace('slots 40','slots 48')+
                ' --similar 3 --fence 13 --batch --prefer e2h --warm 8 --limit 1585000',WIN)
    gaps=set('d2 c1 e1 a5h c5h a2h c2h a1h f2v b1v c1v'.split())
    proven,n=run(fast,folder,True,expected_missing=gaps)
    evidence={a:(m,j,PART) for a,(m,j) in proven.items()}
    for key in ('ten-break','ten-break-2'):
        base=Path('recipes',key)
        p=json.loads((base/'recipe.json').read_text())
        check((p['target'],p['stock'],p['sign'])==(38,10,1))
        more,total=replay_set.run(SimpleNamespace(engine=folder/'streamwide',verify=folder/'verify'),base)
        n+=total
        for seq,m,src,j,d in more:
            a=seq[-1]
            check(tuple(seq[:-1])==line and a in legal and a not in evidence and d<=38 and m)
            replay(7,7,10,2,[*seq,m],complete=m in finish_now(legal[a]))
            evidence[a]=m,j,str(src)
    safe=next(case for case in inventory if case.key==SAFE)
    check(safe.line==PREFIX+' f2v' and not safe.win)
    delays,total=run(safe,folder)
    n+=total
    check(len(legal)==40 and set(legal)-set(evidence)=={'f2v'} and len(delays)==34)
    print(PREFIX,'on 7x7 with ten walls each')
    print('Only f2v prevents a P2 win by turn 38. All 34 replies checked.')
    print('P2 wins by turn 38 against each of the other 39 moves.',dict(Counter(m for m,j,k in evidence.values())))
    print(n,'checked records')
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['opening','turn','move','P2 wins by 38','answer','claim','file'])
            for a in sorted(legal):
                w.writerow([PREFIX,9,a,'yes' if a in evidence else 'no',*evidence.get(a,('',total,SAFE))])
            for a,(m,j) in sorted(delays.items()):
                w.writerow([safe.line,10,a,'no',m,j,SAFE])
if __name__=='__main__':main()
