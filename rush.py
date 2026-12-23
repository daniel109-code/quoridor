#!/usr/bin/env python3
"""Check every legal first wall on the line d2 d6 d3 d5 W d4 d5 d3 d6."""
import csv, argparse
from pathlib import Path
from collections import Counter
from proof_batches import measure
from extensions import request_lines
from seven_order import play,check,audit,WALLS
from seven_progress import reflected
from replay import replay
from order_gate import finish_now

def trial(wall):
    return tuple(('d2 d6 d3 d5 '+wall+' d4 d5 d3 d6').split())

def tests():
    pos=play(('d2','d6','d3','d5'))
    table={}
    for i,t in pos.legal():
        if i not in WALLS:continue
        line=trial(i)
        for act in line[5:]:
            t=t.apply(act)
            if t is None:break
        if t is None:continue
        check(t==play(line) and t.who and not finish_now(t))
        replay(7,7,5,2,line,complete=False)
        audit(t,line)
        blocks=[]
        for m,s in t.legal():
            if 'd7' not in finish_now(s):
                if i not in ('c6h','d6h'):check(m in ('d6h','c6h') and m in WALLS,i,m)
                replay(7,7,5,2,[*line,m],complete=False)
                blocks.append(m)
            else:
                replay(7,7,5,1,[*line,m,'d7'])
        table[i]=tuple(sorted(blocks))
    check(len(table)==66 and all(reflected(k) in table for k in table))
    return table

def solve(opt):
    table=tests()
    answers={}
    total=0
    for sign,folder in [(1,opt.wins),(-1,opt.delays)]:
        for path in sorted(folder.glob('*.qb.zst')):
            stem=path.name[:-7]
            source=folder/(stem+'.lines')
            if not source.exists():continue
            entries=list(request_lines(source))
            keys=[key for key in entries if len(key)==9 and key==trial(key[4]) and key[4] in table]
            if not keys:continue
            extra=[(*seq,m) for seq in keys for m in table[seq[4]] if m in ('c6h','d6h')] if sign<0 else []
            verified,n=measure(path,keys+extra,opt.verify,sign=sign)
            total+=n
            proofs={k:(m,idx,d) for k,m,_,idx,d in verified}
            check(set(keys)<=proofs.keys() and n>0,path)
            print(stem,n,'claims',len(keys),'positions',len(verified)-len(keys),'extra replies',flush=True)
            for seq in keys:
                move,idx,d=proofs[seq]
                wall=seq[4]
                if sign==1:check(d<=60 and (not move or move in table[wall]))
                else:check(d>=60 and not move)
                replies={b:proofs.get((*seq,b),('',0,0))[0] for b in table[wall]}
                for flip in [False,True]:
                    f=reflected if flip else (lambda m:m)
                    j=f(wall)
                    check(play(trial(j))==(play(seq).flip() if flip else play(seq)))
                    if j in answers:
                        check(answers[j][0]==sign,j)
                        continue
                    cells={f(b):f(r) if r else '' for b,r in replies.items()}
                    for b,r in cells.items():
                        if r:replay(7,7,5,1,[*trial(j),b,r],complete=False)
                    answers[j]=(sign,' '.join(trial(j)),f(move) if move else '',cells.get('c6h',''),cells.get('d6h',''),str(path),idx,int(flip))
    print('Checked claims',total,'cases',len(answers),'of',len(table))
    both=Counter(r[0] for r in answers.values())
    print('P2 can force by turn 60',both[1],'P2 cannot force by turn 60',both[-1])
    print('Denials',*sorted(k for k in answers if answers[k][0]<0))
    missing=sorted(set(table)-answers.keys())
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('first_wall P2_by_60 history P2 P1_after_c6h P1_after_d6h proof record reflected'.split())
            for k in sorted(table):
                if k in answers:
                    sign,*row=answers[k]
                    w.writerow([k,'yes' if sign==1 else 'no',*row])
                else:w.writerow([k,'open',' '.join(trial(k))]+['']*6)
    if missing:
        print('Unclassified',*missing)
        raise SystemExit(3)
    bad=set('a1h a6h b1h b1v b2h b2v c1h c1v c2h c2v c3v'.split())
    bad.update(map(reflected,list(bad)))
    check({w for w,a in answers.items() if a[0]<0}==bad)
    for w in bad:
        check(table[w]==('c6h','d6h') and answers[w][3:5]==('e6','c6'),w,answers[w])
    for w in set(table)-bad:
        check(answers[w][2] in (('d2',) if w in ('c6h','d6h') else ('c6h','d6h')),w)
    print('All 22 denials use e6 after c6h and c6 after d6h.')
    print('All 66 legal choices checked.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    p.add_argument('--wins',type=Path,default=Path('certificates/rush-60'))
    p.add_argument('--delays',type=Path,default=Path('certificates/deny-60'))
    p.add_argument('--csv',type=Path)
    solve(p.parse_args())
