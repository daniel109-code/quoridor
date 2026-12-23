#!/usr/bin/env python3
"""Check when a straight jump saves the five-wall game, and when it fails."""
import argparse,csv,json
from pathlib import Path
from seven_order import play,audit,check
from replay import replay
from draw7 import show
from replay_set import run

def after(wall,step):
    return tuple(('d2 d6 d3 d5 c3v '+wall+' f2h '+step).split())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    parser.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    parser.add_argument('--folder',type=Path,default=Path('certificates'))
    parser.add_argument('--recipes',type=Path,default=Path('recipes'))
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--cycles',type=Path)
    opt=parser.parse_args()
    opt.check_only=not opt.cycles
    starts=[after(w,s) for w in ('c5h','e5h') for s in ('c5','d4')]
    jump=after('c5h','d4')+('d5','d4v')
    draw=after('e5h','d4')+('d5',)
    wins={}
    total=0
    for folder in ('center-switch','center-two','jump-entries','jump-last'):
        path=opt.recipes/folder
        meta=json.loads((path/'recipe.json').read_text())
        check(meta.get('stock',5)==5 and meta['target']==60 and meta['sign']==1)
        matched,n=run(opt,path)
        total+=n
        for seq,act,_,number,bound in matched:
            if seq[:-1] not in starts+[jump]:continue
            check(bound<=60 and bound%2==0 and act and play(seq).apply(act),seq,act,bound)
            wins[seq]=('P2 wins by ply 60',act,folder,number)
    cycles=show('jump-e5h',list(draw),opt)
    for seq,res in [(draw,('draw','','jump-e5h','both roots')),(jump[:-1],('P2 wins by ply 60','d4v','all replies','below'))]:
        check(seq not in wins)
        wins[seq]=res
    rows=[]
    for prefix in [jump]+starts:
        replay(7,7,5,1,list(prefix),complete=False)
        q=play(prefix)
        legal=dict(q.legal())
        check(not q.who and len(legal)==audit(q,prefix)==(59 if prefix==jump else 64))
        covered=0
        for m in legal:
            seq=prefix+(m,)
            # The two walls can occur in reverse order with the same
            # stocks, pawn squares, side to play and remaining deadline.
            if seq not in wins:
                source=next((k for k in wins if len(k)==len(seq) and play(k)==legal[m]),None)
                check(source and source!=draw and source!=jump[:-1],'missing move',seq)
                result,act,folder,record=wins[source]
                wins[seq]=(result,act,folder+' via '+' '.join(source),record)
            check(seq in wins,'missing move',seq)
            outcome,act,source,record=wins[seq]
            if seq!=draw:
                check(legal[m].apply(act) and outcome=='P2 wins by ply 60')
                covered+=1
            rows.append([' '.join(prefix),m,*wins[seq]])
        print('After',*prefix,'P2 wins by ply 60 against',covered,'of',len(legal),'moves.')
    check(len(rows)==len(wins)==315)
    if opt.csv:
        with opt.csv.open('w') as stream:
            out=csv.writer(stream,lineterminator='\n')
            out.writerow(['after','P1 move','outcome','P2 response','evidence','record'])
            out.writerows(rows)
    if opt.cycles:
        with opt.cycles.open('w') as stream:
            out=csv.writer(stream,lineterminator='\n')
            out.writerow(['line','ply','player','move','P1_target_byte','P2_target_byte'])
            out.writerows(cycles)
    print(total,'finite proof records and both unbounded defenses checked.')
    print('ACCEPT c5 wins after either wall. With c5h, d4 also wins.')
    print('ACCEPT after e5h f2h d4, the game is drawn. Only the jump to d5 holds.')
if __name__=='__main__':main()
