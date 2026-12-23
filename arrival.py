#!/usr/bin/env python3
"""Find verified P2 replies that join a different history one turn later."""
from argparse import ArgumentParser
from collections import defaultdict, Counter
import csv
from pathlib import Path
from seven_order import order,groups,play,audit,check,cases,reflected,WALLS
from pawnlift import receipts
from replay import replay

def targets():
    # Key exact positions after an independently checked P2 action. This
    # requires a uniform action across any alternative P1 squares covered
    # by the proof. A checker reply of -1 is never usable for this purpose.
    result={}
    for path,move,file,idx,d in receipts():
        if not move:continue
        pos=play(path).apply(move)
        if pos is None:
            replay(7,7,5,2,[*path,move])
            continue
        seq=(*path,move)
        check(pos.who==0)
        replay(7,7,5,2,seq,complete=False)
        left=(d-len(seq))//2
        check(left>=1)
        key=pos.normal()
        if key not in result or result[key][0]>left:
            result[key]=(left,seq,pos,file,idx)
    return result

def options(seq,book,end):
    s=play(seq)
    check(s.who==1)
    left=(end-len(seq)-1)//2
    for m,p in s.legal():
        ref=book.get(p.normal())
        if ref and ref[0]<=left:
            old,basis,t,src,idx=ref
            check(t==p or t.flip()==p)
            replay(7,7,5,2,[*seq,m],complete=False)
            yield (m,old,basis,p!=t,str(src),idx)

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--queue',type=Path)
    parser.add_argument('--audit',action='store_true')
    opt=parser.parse_args()
    book=targets()
    print('Distinct checked positions after a specified P2 move',len(book),flush=True)
    records=[];rows=[]
    for case in cases[:2]:
        remaining=order(case,verify=opt.audit)
        openeds=defaultdict(list)
        count=Counter()
        for key,paths in sorted(remaining.items()):
            wins=0
            for line in paths:
                choices=list(options(line,book,case.deadline))
                if not choices:continue
                wins+=1
                m,depth,basis,mirror,src,idx=min(choices,key=lambda c:c[1])
                records.append([case.deadline,' '.join(line),m,depth,' '.join(basis),int(mirror),src,idx])
            check(wins in (0,len(paths)),(wins,paths))
            if wins:
                count[len(key.walls)]+=1
            else:
                openeds[key]+=paths
        print('Additional resolutions by number of P1 walls',dict(count),'still open',len(openeds))
        for n in (2,1,0):
            left={k:v for k,v in openeds.items() if len(k.walls)==n}
            parts=groups(left)
            for path,actions in parts:rows.append([case.deadline,n,' '.join(path),' '.join(actions),len(actions)])
    if opt.csv:
        with opt.csv.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('target_ply prefix P2_choice P2_remaining proved_sequence reflected checker claim_number'.split())
            w.writerows(records)
    if opt.queue:
        with opt.queue.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('target_ply P1_walls prefix P1_next count'.split());w.writerows(rows)

if __name__=='__main__':main()
