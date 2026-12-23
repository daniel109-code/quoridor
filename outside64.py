#!/usr/bin/env python3
"""Check both sides of the time bound at the late b3 position."""
from pathlib import Path
from types import SimpleNamespace
import argparse, csv
from seven_order import check,play
from replay import replay
from replay_set import run
from seven import decode

prefix='d2 d6 c5v d5 d4h e5 d3 f5 f4h f6 c3 c3h b3'
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--folder',type=Path,default=Path('build/seven'))
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    a.add_argument('--csv',type=Path)
    opt=a.parse_args()
    state=play(prefix.split())
    check(state.who and state.pawns==('b3','f6'))
    replay(7,7,5,2,prefix.split(),complete=False)
    results=[]
    for name,d,engine,expected in [('62-lower',62,'cyclic',''),('64-upper',64,'streamwide','a3h')]:
        root=Path('recipes','outside-b3-'+name)
        import json
        params=json.loads((root/'recipe.json').read_text())
        check(params['target']==d and params['sign']==(1 if expected else -1) and params.get('stock',5)==5)
        rows,n=run(SimpleNamespace(verify=opt.verify,engine=opt.folder/engine),root)
        (moves,action,path,record,ply),=rows
        check(action==expected and ply==d and moves==tuple(prefix.split()))
        results.append([prefix,d,params['sign'],action,n,record,str(path)])
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['position','ply','sign','P2','claims','record','recipe'])
            w.writerows(results)
    print('ACCEPT P2 can force the goal in exactly 51 more plies, by ply 64 via a3h. No win by ply 62.')
if __name__=='__main__':main()
