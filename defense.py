#!/usr/bin/env python3
"""Identify the first P2 reply in each branch of a 7x7 or 9x9 five-wall delay."""
from argparse import ArgumentParser
from collections import Counter
import csv
from pathlib import Path
import re
from split import after_choice


def check(ok,*args):
    if not ok:raise ValueError(*args)


def openings(n=9):
    files='abcdefghi'[:n]
    mid=n//2
    pawns=[files[mid]+'2',files[mid-1]+'1',files[mid+1]+'1']
    for name in pawns+[f'{f}{r}{o}' for o in 'hv' for r in range(1,n) for f in files[:-1]]:
        pairs=after_choice(n,n,5,1,name)
        code=pairs[0][0][1]
        yield code,name,{r[1]:r[0] for _,r in pairs}


def from_log(path,d):
    # The search log contains a record for each new expensive branch
    # and every fresh claim within three plies of the start. Infer
    # unsearched mirror partners only by left/right reflection.
    result={}
    def flip(m):
        return m^7 if m<128 else m+8-2*((m-128)%9)
    for line in path.read_text().splitlines():
        if not line.startswith('closed 1 '):continue
        row=line.split()
        x,y,a,b,time,turn=map(int,row[2:8])
        walls=int(row[9],16)|(int(row[10],16)<<64)
        t,m,r=map(int,row[11:14])
        check((y,b,time,turn)==(76,5,d-1,0) and t<=-time and r<=b and m>=0,line)
        on=int(row[14],16)|(int(row[15],16)<<64)
        off=int(row[16],16)|(int(row[17],16)<<64)
        check(not (on&~walls or off&walls),line)
        if not walls and x==4:
            check(a==4,line)
            continue # Hypothetical expenditure without a specified wall.
        check((walls.bit_count(),a,x) in [(0,5,3),(0,5,5),(0,5,13),(1,4,4)],line)
        action=walls.bit_length()-1 if walls else 128+x
        result[action]=m
        if flip(action)!=action:result[flip(action)]=flip(m)
    return result


def from_monitor(path,d,count,n=9):
    total=3+2*(n-1)**2
    rows=path.read_text().splitlines()
    if n==7 and d>=25:
        check(re.fullmatch(r'Induction assumptions=\d+ discharged=\d+ max_debts=\d+ left=0 finite=1',rows[-1]),rows[-1])
        rows.pop()
    check(rows[0]==f'AUDIT {n}x{n} stock=5 target=P1 turns={d} sign=-1 total={total} prefix=',rows[0])
    result={}
    for line in rows[1:-1]:
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',line)
        check(m,line)
        act,i,left,reply=map(int,m.groups())
        check(act not in result and 1<=i<=count and left==total-1-len(result),line)
        result[act]=reply
    check(rows[-1]==f'COVERED {total}/{total} missing=',rows[-1])
    return result


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('plies',type=int)
    parser.add_argument('--size',type=int,choices=(7,9),default=9)
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--monitor',type=Path,help='use the checker coverage report instead of the search transcript')
    parser.add_argument('--receipt',type=Path)
    parser.add_argument('--transcript',type=Path)
    args=parser.parse_args()
    p=args.plies
    n=args.size
    total=3+2*(n-1)**2
    forward='abcdefghi'[n//2]+str(n-1)
    d=(p+1)//2
    check(p%2==1 and p>1,p)
    method='cyclic' if n==7 and p>=49 else 'flip'
    name=f'{n}-{n}-5-{p}.{method}.log'
    receipt=(args.receipt or Path('results','verify-'+name)).read_text().strip()
    m=re.fullmatch(fr'ACCEPT {n}x{n} stock=5 target=P1 plies={p} NO_WIN_WITHIN_BOUND records=(\d+)',receipt)
    check(m,receipt)
    if args.monitor or n==7:
        book=from_monitor(args.monitor or Path('results','coverage-'+name),d,int(m[1]),n)
        source='checker'
    else:
        transcript=args.transcript or Path('results','stream-'+name)
        book=from_log(transcript,d)
        source='search transcript and reflection'
    rows=[]
    for act,opening,legal in openings(n):
        reply=legal[book[act]]
        left='abcdefghi'[n//2-1]+str(n-1)
        if opening in (left+'h',forward+'h'):check(forward not in legal.values(),opening)
        rows.append((opening,reply))
    check(len(book)==len(rows)==len(set(rows))==total)
    print(f'{n}x{n} five walls each, P1 denied through ply {p}. Read replies from {source}.')
    print(f'All {total} openings covered with legal replies.',dict(Counter(q for _,q in rows)))
    print(f'Exceptions to {forward}',[(a,b) for a,b in rows if b!=forward])
    if args.csv:
        with args.csv.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['opening','p2_reply'])
            w.writerows(rows)


if __name__=='__main__':main()
