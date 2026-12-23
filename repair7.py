#!/usr/bin/env python3
"""Contrast a verified winning reply with an exact counterexample to a different continuation."""
from pathlib import Path
from types import SimpleNamespace
import argparse, csv, json
from seven_order import check,play,audit
from replay import replay
from replay_set import run
from order_gate import finish_now

prefix='d2 d6 d3 d5 c2v d5h d4 d3 c4'

def check_sets(folder, verifier):
    base=tuple(prefix.split())
    entry=base+('c4h',)
    lost=base+('b5h','b4','d2','d1h')
    for s in (entry,lost):
        replay(7,7,5,2,s,complete=False)
    q=play(entry)
    check(not q.who and not finish_now(q))
    moves=dict(q.legal())
    check(audit(q,entry)==len(moves)==63)
    check(play(lost).who and play(lost).pawns==('b4','d2'))
    engine=SimpleNamespace(verify=verifier,engine=folder/'streamwide')
    records=0
    done={}
    lines=[]
    for name,d,sign in [('c4h-repair',60,1),('b4-last-43-upper',43,1),('b4-last-41-lower',41,-1)]:
        path=Path('recipes',name)
        p=json.loads((path/'recipe.json').read_text())
        check(p['target']==d and p.get('stock',5)==5 and p['sign']==sign)
        answers,n=run(engine,path)
        records+=n
        if d==60:
            for seq,act,file,j,h in answers:
                check(seq[:-1]==entry and seq[-1] in moves and seq[-1] not in done)
                check(play(seq)==moves[seq[-1]] and 11<h<=60 and h%2==0)
                done[seq[-1]]=[' '.join(seq),'P2','wins by',h,act,str(file),j]
            check(moves.keys()==done.keys())
            lines.extend(done[m] for m in moves)
        else:
            (seq,act,file,j,h),=answers
            check(seq==lost and h==d and (not act if sign>0 else bool(act)))
            lines.append([' '.join(lost),'P1','wins by' if sign>0 else 'denied through',h,act,str(file),j])
    return lines,records

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--folder',type=Path,default=Path('build/seven'))
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    a.add_argument('--csv',type=Path)
    opt=a.parse_args()
    rows,n=check_sets(opt.folder,opt.verify)
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['position','target','conclusion','ply','P2','source','record'])
            w.writerows(rows)
    print('ACCEPT after',prefix,'P2 wins by ply 60 via c4h against all 63 P1 replies.')
    print('After b5h b4 d2 d1h P1 wins in exactly 30 further plies, on ply 43.')
    print('The latter statement includes d2. Other P2 moves after b5h b4 are unrestricted.')
    print(n,'checked claims')
if __name__=='__main__':main()
