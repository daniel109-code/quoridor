#!/usr/bin/env python3
"""Read the P1 answer to every P2 reply in the d8h delay through ply 44."""
from argparse import ArgumentParser
import csv
from collections import defaultdict
from pathlib import Path
import re
from split import after_choice
from replay import replay


def check(ok,*details):
    if not ok:raise ValueError(*details)


def extract(csv_path=None,monitor=None):
    base=Path('results')
    key='9-9-10-44.batch'
    expected={r[1]:r[0] for _,r in after_choice(9,9,10,2,'d8h')}
    check(len(expected)==126)
    results={}
    action=None
    ordered=[]
    for line in (base/f'stream-{key}.log').read_text().splitlines():
        if line.startswith('TRY '):
            check(action is None,line)
            _,name,code,cost=line.split()
            action=int(code.split('=')[1])
            check(expected[action]==name and action not in results,line)
            answer=None
        if line.startswith('closed 0 '):
            check(action is not None and answer is None,line)
            fields=line.split()
            x,y,a,b,d,us=map(int,fields[2:8])
            need=int(fields[9],16)|(int(fields[10],16)<<64)
            t,m,r=map(int,fields[11:14])
            on=int(fields[14],16)|(int(fields[15],16)<<64)
            off=int(fields[16],16)|(int(fields[17],16)<<64)
            check((y,b,d,us)==(76,9,21,0) and t<=-21 and r<=b and 0<=m<128,line)
            expected_x,expected_a,wall=(4,9,1<<action) if action<128 else (action-128,10,0)
            check((x,a,need)==(expected_x,expected_a,8|wall) and not(on&~need or off&need),line)
            move=chr(97+m%8)+str(8-(m%64)//8)+'hv'[m//64]
            answer=m,move
        if line.startswith('DONE '):
            check(action is not None and answer is not None and line.startswith(f'DONE {name} id={action} '),line)
            results[action]=answer
            ordered.append(action)
            action=None
    check(set(results)==set(expected) and action is None)
    rows=(monitor or base/f'coverage-{key}.log').read_text().splitlines()
    check(rows[0]=='AUDIT 9x9 stock=10 target=P2 turns=22 sign=-1 total=126 prefix=3,')
    check(rows[-1]=='COVERED 126/126 missing=' and len(rows)==128)
    rec=0
    for i,line in enumerate(rows[1:-1]):
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+)(?: reply=(-?\d+))?',line)
        check(m,line)
        act,count,left=map(int,m.groups()[:3])
        check(ordered[i]==act and count>rec and left==125-i,line)
        if monitor or m[4]:check(m[4] and int(m[4])==results[act][0],line)
        rec=count
    check((base/f'verify-{key}.log').read_text().strip()==
          f'ACCEPT 9x9 stock=10 target=P2 plies=44 NO_WIN_WITHIN_BOUND records={rec+2}')
    check((base/f'branch-{key}.log').read_text().strip()==
          f'ACCEPT_BRANCH 9x9 stock=10 target=P2 turns_left=22 NO_WIN_WITHIN_BOUND records={rec+1} line=3')
    by=defaultdict(list)
    table=[]
    for act,reply in expected.items():
        m,move=results[act]
        used,jumps=replay(9,9,10,1,['d8h',reply,move],complete=False)
        check(used==2+int(act<128) and not jumps)
        by[move].append(reply)
        table.append(('d8h',reply,move))
    if csv_path:
        with csv_path.open('w',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(('P1_opening','P2_reply','P1_answer'))
            writer.writerows(table)
    print(f'{len(table)} verified three-ply prefixes read from the search log. All P2 replies represented once.')
    for move,actions in sorted(by.items(),key=lambda q:len(q[1])):
        print(f'{move} in {len(actions)} cases',*sorted(actions))


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--monitor',type=Path,help='Optional monitor log from a replay with reply numbers')
    args=parser.parse_args()
    extract(args.csv,args.monitor)
