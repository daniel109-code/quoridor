#!/usr/bin/env python3
"""Certify a win and matching lower bound in the central five-wall opening."""
from pathlib import Path
import argparse, csv, json
from seven_order import check,play
from replay import replay
from replay_set import run

PARENT=tuple('d2 d6 d3 d5 b2h c5h e3 d4 e4 e5h d2h'.split())
AFTER=PARENT+('c4',)

def verify(opt):
    q=play(PARENT)
    check(q.who==1 and q.apply('c4')==play(AFTER))
    replay(7,7,5,2,AFTER,complete=False)
    tests=[('pivot-cross-56',AFTER,56,1),('pivot-cross-54-lower',AFTER,54,-1)]
    if opt.parent:tests.append(('pivot-cross-start-54',PARENT,54,-1))
    records=0
    rows=[]
    for tag,h,t,sign in tests:
        f=Path('recipes',tag)
        params=json.loads((f/'recipe.json').read_text())
        check(params['target']==t and params['sign']==sign and params.get('stock',5)==5)
        results,n=run(opt,f)
        (seq,m,path,j,end),=results
        check(h==seq and end==t)
        if m:check(play(h).apply(m) and sign==-1 and h==AFTER)
        rows.append([' '.join(h),'P2 wins by' if sign==1 else 'P2 denied through',t,m,str(path),j])
        records+=n
    print('ACCEPT P2 wins on ply 56, exactly 44 plies after',*AFTER)
    if opt.parent:
        print('P2 wins in 45 further plies via c4 and cannot win faster after',*PARENT)
    print(records,'records checked')
    return rows

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    a.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    a.add_argument('--parent',action='store_true')
    a.add_argument('--csv',type=Path)
    opt=a.parse_args()
    rows=verify(opt)
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['position','conclusion','ply','P1 defense','source','record'])
            w.writerows(rows)
