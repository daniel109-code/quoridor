#!/usr/bin/env python3
"""Compare certified first responses across stocks on the seven-square board."""
import csv
import re
from argparse import ArgumentParser
from pathlib import Path
from seven import decode,check
from replay import replay

def read(k,t,method):
    name=f'7-7-{k}-{t}.{method}'
    verdict=Path(f'results/verify-{name}.log').read_text().strip()
    match=re.fullmatch(fr'ACCEPT 7x7 stock={k} target=P1 plies={t} NO_WIN_WITHIN_BOUND records=(\d+)',verdict)
    check(match,verdict)
    n=int(match[1])
    log=Path(f'results/coverage-{name}.log').read_text().splitlines()
    check(log[0]==f'AUDIT 7x7 stock={k} target=P1 turns={(t+1)//2} sign=-1 total=75 prefix=',log[0])
    check(log[-1]=='COVERED 75/75 missing=')
    moves={}
    for line in log[1:-1]:
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(\d+)',line)
        check(m,line)
        src,i,left,dst=map(int,m.groups())
        a,b=decode(src,1),decode(dst,1)
        check(0<i<n and left==74-len(moves) and a not in moves)
        replay(7,7,k,2,[a,b],complete=False)
        moves[a]=b
    check(len(moves)==75)
    print(f'{k} walls each, P1 cannot force a win through {t}. All 75 answers checked.')
    return moves

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path)
    opt=parser.parse_args()
    base=read(10,31,'setup')
    for k in (9,8,7,6):
        choices=read(k,31 if k>6 else 29,'preempt')
        check(base==choices,(k,set(base.items())-set(choices.items())))
    print('All five maps agree.')
    if opt.csv:
        with opt.csv.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['P1_opening','P2_defense','P1_denied_through_6_each','P1_denied_through_7_to_10_each'])
            for a,b in sorted(base.items()):w.writerow([a,b,29,31])

if __name__=='__main__':main()
