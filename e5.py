#!/usr/bin/env python3
"""Check the coverage transcript of the 7×7 five-wall e5 continuation against legal moves."""
from argparse import ArgumentParser
import csv
from collections import Counter
import re
from pathlib import Path
from branches import inventory
from replay import replay
from seven import decode,check


def table(base):
    upper=base.win
    sign=1 if upper else -1
    n,k,p,t,d=base.request()
    record_count=int(base.row()[-3])
    prefix=base.line.split()
    expected={}
    for i in [*range(36),*range(64,100),*range(128,177)]:
        move=decode(i,p)
        try:replay(n,n,k,p,[*prefix,move],complete=False)
        except ValueError:continue
        expected[i]=move
    notices=Path(f'results/coverage-{base.key}.log').read_text().splitlines()
    num=len(expected)
    check(num==(71 if upper else 72) and p==2 and k==5 and t==(54 if upper else 52))
    check(notices[0]==f'AUDIT 7x7 stock=5 target=P2 turns={d} sign={sign} total={num} prefix='+base.encoded()+',')
    check(notices[-1]==f'COVERED {num}/{num} missing=')
    choices={}
    for line in notices[1:-1]:
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',line)
        check(m,line)
        q,pos,left,response=map(int,m.groups())
        check(q in expected and q not in choices and 0<pos<record_count and left==num-1-len(choices) and response>=0,line)
        answer=decode(response,p)
        replay(n,n,k,p,[*prefix,expected[q],answer],complete=False)
        choices[q]=answer
    check(expected.keys()==choices.keys())
    print('After',base.line,len(choices),'continuations checked.',dict(Counter(choices.values()).most_common()))
    ordinary='e4' if upper else 'd5'
    print('Exceptions to',ordinary,[(move,choices[i]) for i,move in expected.items() if choices[i]!=ordinary])
    return [(base.line,t,move,choices[i]) for i,move in expected.items()]


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--csv',type=Path)
    args.add_argument('--lower',action='store_true',help='check the replies to P2 after d4')
    opt=args.parse_args()
    base=next(b for b in inventory if b.key==('7-7-5-52.e5-d4' if opt.lower else '7-7-5-54.e5'))
    rows=table(base)
    if opt.csv:
        with opt.csv.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(('prefix P2_denied_through_ply P2_move P1_reply' if opt.lower else 'prefix P2_wins_by_ply P1_move P2_reply').split())
            w.writerows(rows)
