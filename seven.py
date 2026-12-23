#!/usr/bin/env python3
"""Verify two 7x7 defenses from their proof streams, and read the first replies."""
from argparse import ArgumentParser
from collections import Counter
import csv
from pathlib import Path
import re
import struct
from contextlib import contextmanager
from tempfile import TemporaryFile
import subprocess as sp
from replay import replay
from split import after_choice


def check(ok,*details):
    if not ok: raise ValueError(*details)


@contextmanager
def read(folder,plies):
    raw=folder/f'7-7-10-{plies}.live.qb'
    if raw.is_file():
        with raw.open('rb') as f:
            yield f
    else:
        with TemporaryFile() as f:
            sp.run(['zstd','-qdc',str(raw)+'.zst'],stdout=f,check=True)
            f.seek(0)
            yield f


def continuation(verifier,data,depth):
    # This pair uses QP4. The last record is an existential wall
    # choice with one child and no route. Recheck the child as QP5.
    data.seek(0)
    check(data.readline(128)==f'QP4 7 7 10 2 {depth}\n'.encode())
    body=data.tell()
    tail=struct.Struct('<IBBBbBBhQQQQBBIBIIQ')
    endpos=data.seek(-tail.size,2)
    root=tail.unpack(data.read(tail.size))
    slot,x,y,us,t,r,c,act,_,_,_,_,links,key,child,route,end,last,n=root
    check((x,y,us)==(3,45,0) and t<=-depth and r<=10<=c)
    check(0<=act==key<128 and links==1 and route==end==0 and last==slot and child and n>1)
    h=f'QP5 7 7 10 2 {depth} 1 {act}\n'.encode()
    # Stream the prefix so even large certificates use bounded Python memory.
    data.seek(body)
    with TemporaryFile() as notices, sp.Popen([verifier,'--watch-deny'],stdin=sp.PIPE,
                                             stdout=sp.PIPE,stderr=notices) as proc:
        proc.stdin.write(h)
        while data.tell()<endpos:
            block=data.read(min(endpos-data.tell(),1<<19))
            check(block)
            proc.stdin.write(block)
        proc.stdin.write(struct.pack('<IIQ',0,child,n-1))
        proc.stdin.close()
        receipt=proc.stdout.read().decode().strip()
        check(proc.wait()==0)
        notices.seek(0)
        return act,receipt,notices.read().decode().splitlines()


def decode(v,p):
    if v>=128:
        i=v-128
        check(i<49)
        return chr(97+i%7)+str(1+i//7 if p==1 else 7-i//7)
    check(0<=v and v%64<36)
    x,y=v%64%6,v%64//6
    return chr(97+x)+str(1+y if p==1 else 6-y)+'hv'[v//64]


def book(verifier,folder,p,bound):
    depth=(bound+1)//2
    check(bound==2*depth-2+p)
    with read(folder,bound) as raw:
        result=sp.run([verifier]+(['--watch-deny'] if p==1 else []),stdin=raw,capture_output=True,check=True)
        receipt=result.stdout.decode().strip()
        check(re.fullmatch(fr'ACCEPT 7x7 stock=10 target=P{p} plies={bound} NO_WIN_WITHIN_BOUND records=\d+',receipt))
        print(receipt)
        if p==2:
            action,receipt,monitor=continuation(verifier,raw,depth)
            check(re.fullmatch(fr'ACCEPT_BRANCH 7x7 stock=10 target=P2 turns_left={depth} NO_WIN_WITHIN_BOUND records=\d+ line={action}',receipt))
            print(receipt)
        else:
            monitor=result.stderr.decode().splitlines()
    if p==1:
        names=['d2','c1','e1']+[f'{f}{r}{o}' for o in 'hv' for r in range(1,7) for f in 'abcdef']
        expected={after_choice(7,7,10,p,m)[0][0][1]:m for m in names}
        prefix=''
        check(len(expected)==75)
    else:
        first=decode(action,p)
        choices=after_choice(7,7,10,p,first)
        expected={r[1]:r[0] for _,r in choices}
        prefix=str(choices[0][0][1])+','
        check(len(expected)==len(choices) and prefix==str(action)+',')
    num=len(expected)
    check(monitor[0]==f'AUDIT 7x7 stock=10 target=P{p} turns={depth} sign=-1 total={num} prefix={prefix}',monitor[0])
    check(monitor[-1]==f'COVERED {num}/{num} missing=')
    answers={}
    for line in monitor[1:-1]:
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',line)
        check(m,line)
        a,n,rem,r=map(int,m.groups())
        check(a not in answers and rem==num-1-len(answers) and r>=0 and n>0,line)
        check(decode(a,p)==expected[a])
        answers[a]=decode(r,p)
    check(answers.keys()==expected.keys())
    rows=[]
    for a,name in expected.items():
        moves=([first] if p==2 else [])+[name,answers[a]]
        replay(7,7,10,3-p,moves,complete=False)
        rows.append((f'P{p}',bound,*moves,*([''] if p==1 else [])))
    print(f'{num} legal replies to P{p} checked.',dict(Counter(answers.values())))
    return rows


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--verify',type=Path,default=Path('build/verify'))
    args.add_argument('--directory',type=Path,default=Path('certificates'))
    args.add_argument('--csv',type=Path)
    args.add_argument('--first',type=int,default=31,help='P1 deadline in plies')
    args.add_argument('--second',type=int,default=34,help='P2 deadline in plies')
    opt=args.parse_args()
    rows=book(opt.verify.resolve(),opt.directory,1,opt.first)+book(opt.verify.resolve(),opt.directory,2,opt.second)
    if opt.csv:
        with opt.csv.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['denied_player','through_ply','P1_first','P2_first','P1_second'])
            w.writerows(rows)
