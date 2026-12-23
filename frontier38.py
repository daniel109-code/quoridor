#!/usr/bin/env python3
"""Tabulate verified coverage through ply 38. Leave any unproved opening blank."""
import argparse,csv
from collections import Counter
from pathlib import Path
from branches import inventory
from joined_defense import covered
from seven import decode,check
from replay import replay

def report():
    stock=10
    expected,known,_,_=covered(stock,38,'chain')
    base,hits,_,_=covered(stock,38,'vertical',standalone=True)
    check(base==expected)
    for k,item in hits.items():known.setdefault(k,item)
    for entry in inventory:
        seq=entry.line.split()
        if not (entry.key.startswith('7-7-10-38.') and len(seq)==3 and seq[0]=='d6h' and not entry.win):continue
        row=entry.row()
        check(entry.request()==(7,10,2,38,18) and not entry.reply)
        first,x,y=seq
        ids=list(map(int,entry.encoded().split(',')))
        check(ids[0]==3 and x==expected[ids[1]] and decode(ids[2],2)==y)
        replay(7,7,10,1,seq,complete=False)
        known[ids[1]]=(y,str(row[10]),'root')
    def group(move):return move[2] if len(move)==3 else 'pawn'
    counts=Counter(map(group,expected.values()))
    got=Counter(group(expected[k]) for k in known)
    check(counts==Counter(h=33,v=35,pawn=2))
    print('After d6h on 7x7 with ten walls each')
    for kind,label in [('h','horizontal walls'),('v','vertical walls'),('pawn','pawn moves')]:
        print(label,got[kind],'of',counts[kind])
    print('P1 has a checked defense through ply 38 against',len(known),'of',len(expected),'P2 replies.')
    print('P1 replies used',dict(Counter(v[0] for v in known.values())))
    print('Open',*(m for k,m in expected.items() if k not in known))
    if len(known)<len(expected):
        print('Partial coverage only. No conclusion for the initial position at ply 38.')
    return [('d6h',m,'checked' if k in known else 'open',*known.get(k,('','',''))) for k,m in expected.items()]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--csv',type=Path)
    opt=p.parse_args()
    rows=report()
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('opening P2 status P1_response coverage_source record'.split())
            w.writerows(rows)
