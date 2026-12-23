#!/usr/bin/env python3
"""Verify the winning player for every wall allowing a sprint to d6."""
from pathlib import Path
from collections import Counter
import csv, argparse
from rush import tests,trial,reflected,measure,request_lines,replay,play,check

def classify(opt):
    table=tests()
    outcomes={}
    total=0
    for target,folder in [(60,opt.second),(59,opt.first)]:
        side=2-target%2
        for blob in sorted(folder.glob('*.qb.zst')):
            stem=blob.name[:-7]
            source=folder/(stem+'.lines')
            if not source.exists():continue
            keys=[t for t in request_lines(source) if len(t)==9 and t[4] in table and t==trial(t[4])]
            if not keys:continue
            blocks=[(*line,m) for line in keys for m in table[line[4]]] if side==1 else []
            verified,n=measure(blob,keys+blocks,opt.verify,target=target)
            total+=n
            proofs={k:(m,idx,d) for k,m,_,idx,d in verified}
            check(set(keys)<=proofs.keys() and n>0,blob)
            print(stem,n,'claims',len(keys),'positions',len(verified)-len(keys),'extra replies',flush=True)
            for seq in keys:
                move,idx,d=proofs[seq]
                wall=seq[4]
                check(d<=target)
                if side==2:check(move in table[wall])
                else:check(not move and table[wall]==('c6h','d6h'))
                answers={m:proofs[(*seq,m)][0] for m in table[wall] if (*seq,m) in proofs}
                for flip in [False,True]:
                    f=reflected if flip else (lambda m:m)
                    j=f(wall)
                    check(play(trial(j))==(play(seq).flip() if flip else play(seq)))
                    if j in outcomes:
                        check(outcomes[j][0]==side,j)
                        continue
                    cells={f(b):f(r) for b,r in answers.items() if r}
                    for b,r in cells.items():
                        replay(7,7,5,1,[*trial(j),b,r],complete=False)
                    if move:replay(7,7,5,2,[*trial(j),f(move)],complete=False)
                    outcomes[j]=(side,d,' '.join(trial(j)),f(move) if move else '',cells.get('c6h',''),cells.get('d6h',''),str(blob),idx,int(flip))
    print('Checked claims',total,'cases',len(outcomes),'of',len(table))
    both=Counter(r[0] for r in outcomes.values())
    print('P1 wins',both[1],'P2 wins',both[2])
    print('P1 wins after',*sorted(k for k in outcomes if outcomes[k][0]==1))
    print('P1 responses to blocks',Counter(r[4:6] for r in outcomes.values() if r[0]==1))
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('first_wall winner by_ply history P2 P1_after_c6h P1_after_d6h proof record reflected'.split())
            for k in sorted(table):
                if k in outcomes:
                    side,*row=outcomes[k]
                    w.writerow([k,'P'+str(side),*row])
                else:w.writerow([k,'open','',' '.join(trial(k))]+['']*6)
    if missing:=sorted(set(table)-outcomes.keys()):
        print('Unclassified',*missing)
        raise SystemExit(3)
    print('All 66 winners certified.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    p.add_argument('--second',type=Path,default=Path('certificates/rush-60'))
    p.add_argument('--first',type=Path,default=Path('certificates/counter-59'))
    p.add_argument('--csv',type=Path)
    classify(p.parse_args())
