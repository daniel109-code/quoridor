#!/usr/bin/env python3
"""Prove the exact duration after the twelfth move c3h, including all P1 replies."""
from pathlib import Path
from types import SimpleNamespace
import argparse, csv, json
from seven_order import check,play,audit
from replay import replay
from replay_set import run
from order_gate import finish_now
from outside64 import prefix

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--folder',type=Path,default=Path('build/seven'))
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    a.add_argument('--csv',type=Path)
    opt=a.parse_args()
    base=tuple(prefix.split()[:-1])
    q=play(base)
    check(len(base)==12 and not q.who and not finish_now(q))
    replay(7,7,5,2,base,complete=False)
    moves=dict(q.legal())
    check(audit(q,base)==len(moves)==61)
    done={}
    n=0
    for name,d,sign in [('outside-c3h-60',60,1),('outside-b3-64-upper',64,1),('outside-b3-62-lower',62,-1)]:
        folder=Path('recipes',name)
        p=json.loads((folder/'recipe.json').read_text())
        check(p['target']==d and p.get('stock',5)==5 and p['sign']==sign)
        rows,count=run(SimpleNamespace(verify=opt.verify,engine=opt.folder/'streamwide'),folder)
        n+=count
        check(len(rows)==(60 if d==60 else 1))
        for line,move,path,number,end in rows:
            check(len(line)==13 and line[:-1]==base and line[-1] in moves and play(line)==moves[line[-1]])
            m=line[-1]
            if d==60:
                check(m not in done and m!='b3' and end<=60)
                done[m]=[m,move,end,'',str(path),number,'','']
            elif d==64:
                check(m=='b3' and move=='a3h' and end==64 and m not in done)
                done[m]=[m,move,end,'',str(path),number,'','']
            else:
                check(m=='b3' and m in done and not move and end==62)
                done[m][3]=end
                done[m][-2:]=[str(path),number]
    check(done.keys()==moves.keys())
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['P1','P2','P2_wins_by','P2_denied_through','upper','upper_record','lower','lower_record'])
            w.writerows(done[m] for m in moves)
    print('ACCEPT after',' '.join(base),'P2 wins in exactly 52 more plies, on ply 64.')
    print('Of 61 legal P1 responses, only b3 prevents a P2 win by ply 60. P2 plays a3h after b3.')
    print(n,'checked claims')
if __name__=='__main__':main()
