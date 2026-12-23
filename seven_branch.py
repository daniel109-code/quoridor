#!/usr/bin/env python3
"""Verify two defenses against c6v on 7x7 and list replies to the third move."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import struct
import re
import subprocess as sp
from seven import decode,check
from replay import replay

def legal():
    result={}
    for i in [*range(36),*range(64,100),*range(128,177)]:
        move=decode(i,1)
        try:replay(7,7,10,2,['c6v','d1h',move],complete=False)
        except ValueError:continue
        result[i]=move
    check(len(result)==67)
    return result

def analyze(program,path):
    raw=path.read_bytes() if path.is_file() else sp.check_output(['zstd','-qdc',str(path)+'.zst'])
    receipt=sp.run([program],input=raw,stdout=sp.PIPE,check=True).stdout.decode().strip()
    print(receipt)
    check(re.fullmatch(r'ACCEPT_BRANCH 7x7 stock=10 target=P1 turns_left=15 NO_WIN_WITHIN_BOUND records=\d+ line=96',receipt))
    header,body=raw.split(b'\n',1)
    check(header==b'QP5 7 7 10 1 15 1 96')
    tail=struct.Struct('<IBBBbBBhQQQQBBIBIIQ')
    slot,x,y,us,t,r,c,act,_,_,_,_,links,key,child,route,end,last,n=tail.unpack(body[-tail.size:])
    check((x,y,us)==(3,45,0) and t<=-15 and r<=10 and c>=9 and act==key==3 and links==1)
    check(route==end==0 and last==slot and child and n>1 and decode(96,1)=='c6v' and decode(3,1)=='d1h')
    # Drop the verified choice of d1h, then check the universal child
    # from that exact two-move history as a separate branch proof.
    data=b'QP5 7 7 10 1 15 2 96 3\n'+body[:-tail.size]+struct.pack('<IIQ',0,child,n-1)
    checked=sp.run([program,'--watch-deny'],input=data,capture_output=True,check=True)
    receipt=checked.stdout.decode().strip()
    print(receipt)
    check(receipt==f'ACCEPT_BRANCH 7x7 stock=10 target=P1 turns_left=15 NO_WIN_WITHIN_BOUND records={n-1} line=96,3')
    expected=legal()
    notices=checked.stderr.decode().splitlines()
    check(notices[0]=='AUDIT 7x7 stock=10 target=P1 turns=15 sign=-1 total=67 prefix=96,3,')
    check(notices[-1]=='COVERED 67/67 missing=')
    entries={}
    for line in notices[1:-1]:
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',line)
        check(m,line)
        q,pos,left,response=map(int,m.groups())
        check(q in expected and q not in entries and 0<pos<n and left==66-len(entries) and response>=0,line)
        answer=decode(response,1)
        replay(7,7,10,2,['c6v','d1h',expected[q],answer],complete=False)
        entries[q]=answer
    check(expected.keys()==entries.keys())
    return {name:entries[q] for q,name in expected.items()}


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--verify',type=Path,default=Path('build/verify'))
    args.add_argument('--directory',type=Path,default=Path('certificates'))
    args.add_argument('--csv',type=Path)
    opt=args.parse_args()
    side,setup=[analyze(opt.verify.resolve(),opt.directory/f'7-7-10-31.c6v.{mode}.qb') for mode in ('side','setup')]
    print('All 67 continuations after c6v d1h have a checked reply in each proof.')
    print('The two choices agree in',sum(side[k]==setup[k] for k in side),'cases.')
    print('After c6v d1h e2v the checked replies are',', '.join(sorted({side['e2v'],setup['e2v']})))
    if opt.csv:
        with opt.csv.open('w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(['P1_first','P2_first','P1_second','P2_second_side','P2_second_setup'])
            for k in side:writer.writerow(['c6v','d1h',k,side[k],setup[k]])
