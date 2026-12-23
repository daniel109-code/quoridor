#!/usr/bin/env python3
"""Read P1's first two moves in checked five-wall defenses against a fast P2 win."""
import argparse
import csv
from collections import Counter
from pathlib import Path
import re
from replay import replay
from split import after_choice


def check(condition,*args):
    if not condition:raise ValueError(*args)


def book(n,plies):
    key=f'{n}-{n}-5-{plies}'
    d=plies//2
    start=n//2
    a1=start+(n-2)*n
    data=Path('results',f'stream-{key}.log').read_text().splitlines()
    receipt=Path('results',f'verify-{key}.log').read_text().strip()
    ok=re.fullmatch(fr'ACCEPT {n}x{n} stock=5 target=P2 plies={plies} NO_WIN_WITHIN_BOUND records=(\d+)',receipt)
    check(ok and data[-1].startswith('tape claims '+ok[1]+' live slots '),receipt)
    center=chr(97+start)
    opening=center+'2'
    moves={m[1]:m[0] for _,m in after_choice(n,n,5,2,opening)}
    def mirror(m):
        return m+n-1-2*((m-128)%n) if m>=128 else m+n-2-2*((m%64)%(n-1))
    out={}
    root=False
    for line in data:
        if not (line.startswith('closed 2 ') or line.startswith('closed 0 ')):continue
        row=line.split()
        level,x,y,a,b,time,turn=map(int,row[1:8])
        walls=int(row[9],16)|(int(row[10],16)<<64)
        t,m,r=map(int,row[11:14])
        on=int(row[14],16)|(int(row[15],16)<<64)
        off=int(row[16],16)|(int(row[17],16)<<64)
        check(not (on&~walls or off&walls),line)
        check(time==d-level//2 and turn==0 and b==5 and t<=-time and m>=128 and r<=b,line)
        if level==0:
            check(not root and (x,y,a,m)==(start,start+(n-1)*n,5,128+a1) and not walls,line)
            root=True
            continue
        check(y==a1,line)
        if not walls and x==start:
            check(a==4,line)
            continue # An auxiliary query charging a wall without specifying a square.
        check((walls.bit_count(),a,x) in ((0,5,start-1),(0,5,start+1),(0,5,start+n),(1,4,start)),line)
        act=walls.bit_length()-1 if walls else 128+x
        check(act in moves and act not in out,line)
        out[act]=m
        if mirror(act)!=act:out[mirror(act)]=mirror(m)
    check(root and set(moves)==set(out),key)
    for act,reply in moves.items():
        sq=out[act]-128
        answer=chr(97+sq%n)+str(n-sq//n)
        used,jumps=replay(n,n,5,1,[opening,reply,answer],complete=False)
        check(used==int(act<128) and not jumps,key,act)
        yield (n,plies,opening,reply,answer)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--seven',type=int,default=52)
    parser.add_argument('--nine',type=int,default=54)
    args=parser.parse_args()
    rows=[]
    for n,p in [(7,args.seven),(9,args.nine)]:
        outcomes=list(book(n,p))
        rows+=outcomes
        print(f'{n}×{n} P2 denied through {p} plies. {len(outcomes)} P2 replies checked.')
        print('P1 answers from the search log and reflection',dict(Counter(row[-1] for row in outcomes)))
        print('Exceptions to advancing',[(reply,answer) for *_,reply,answer in outcomes if answer[1:]!='3'])
    if args.csv:
        with args.csv.open('w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(('size','P2_denied_plies','opening','P2_reply','P1_answer'))
            writer.writerows(rows)


if __name__=='__main__':main()
