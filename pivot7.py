#!/usr/bin/env python3
"""Check both sides of the comparison at move nine of the five-wall opening."""
import argparse,csv,json
from pathlib import Path
from types import SimpleNamespace
from seven_order import play,audit,check
from order_gate import finish_now
from replay import replay
from replay_set import run
from draw7 import Tape

START=tuple('d2 d6 d3 d5 b2h c5h e3 e5'.split())
DEFENSE=tuple('d2 d6 d3 d5 b2h c5h d4 d3 d2h e3 e4'.split())
def renew(opt):
    roots={m:START+(m,) for m in ['d2h','e4']}
    check(not finish_now(play(START)))
    possible={}
    for step,seq in roots.items():
        replay(7,7,5,1,seq,complete=False)
        q=play(seq)
        check(q.who and not finish_now(q))
        check(audit(q,seq)==(65 if step=='d2h' else 68))
        for m,s in q.legal():possible[seq+(m,)]=s
    found={}
    total=0
    for name in ['pivot-ten','pivot-ten-late']:
        d=Path('recipes',name)
        p=json.loads((d/'recipe.json').read_text())
        check(p.get('stock',5)==5 and p['sign']==1 and p['target']==63)
        data,records=run(opt,d)
        total+=records
        for line,move,file,number,deadline in data:
            check(line in possible and line not in found,line)
            state=play(line)
            check(state==possible[line] and not state.who and 11<=deadline<=63 and deadline%2==1)
            check(move and state.apply(move),line,move)
            found[line]=['P1 wins by',deadline,move,str(file),number]
    sole=roots['e4']+('e3',)
    check(set(possible)-set(found)=={sole})
    for seq in [sole+('d2h',),DEFENSE]:
        replay(7,7,5,1,seq,complete=False)
        check(play(seq)==possible[sole].apply('d2h') and len(seq)==11)
    file=Path('certificates/7-7-5-noloss.pivot-e4-2.live.qb')
    defense=Tape(file,opt.verify,2,DEFENSE)
    total+=defense.n
    found[sole]=['P2 cannot force a win','','d2h',str(file)+'.zst','root']
    check(found.keys()==possible.keys())
    print('ACCEPT after',*START,'P1 wins by ply 63 via d2h against all 65 legal replies.')
    print('After e4 P1 wins by ply 63 against 67 of 68 replies. After e3 P1 avoids defeat via d2h.')
    print(total,'checked claims')
    return [[' '.join(h),*found[h]] for h in possible]

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    a.add_argument('--csv',type=Path)
    opt=a.parse_args()
    rows=renew(opt)
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['position','result','ply','P1','source','record'])
            w.writerows(rows)
