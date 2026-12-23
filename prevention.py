#!/usr/bin/env python3
"""Read the continuations after an independently checked 7x7 defensive wall."""
import csv
import struct
import re
import hashlib
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import subprocess as sp
from seven import decode,check
from replay import replay
from branches import inventory


def replies(program,path,branch):
    raw=path.read_bytes() if path.is_file() else sp.check_output(['zstd','-qdc',str(path)+'.zst'])
    if path.name.endswith('.live.qb'):
        compact=Path(f'results/verify-{branch.key}.live.log').read_text().strip()
        check(re.fullmatch(branch.expected(),compact))
    else:
        check(hashlib.sha256(raw).hexdigest()==branch.digest())
    receipt=sp.run([program],input=raw,stdout=sp.PIPE,check=True).stdout.decode().strip()
    if path.name.endswith('.live.qb'):check(receipt==compact)
    print(receipt)
    check(re.fullmatch(branch.expected(),receipt),receipt)
    n,k,p,t,d=branch.request()
    check(n==7 and k==10 and not branch.win)
    prefix=branch.line.split()
    ids=branch.encoded().split(',')
    head=f'QP5 7 7 10 {p} {d} '
    header,body=raw.split(b'\n',1)
    check(header.decode()==head+str(len(ids))+' '+' '.join(ids))
    tail=struct.Struct('<IBBBbBBhQQQQBBIBIIQ')
    slot,x,y,us,limit,r,c,act,_,_,_,_,links,key,child,route,end,last,count=tail.unpack(body[-tail.size:])
    check(us==0 and limit<=-d and act==key and links==1 and decode(act,p)==branch.reply)
    check(route==end==0 and last==slot and child and count>1)
    ids.append(str(act))
    prefix.append(branch.reply)
    # Verify the preceding record as a standalone proof after the stated choice.
    data=(head+str(len(ids))+' '+' '.join(ids)+'\n').encode()+body[:-tail.size]+struct.pack('<IIQ',0,child,count-1)
    checked=sp.run([program,'--watch-deny'],input=data,capture_output=True,check=True)
    again=checked.stdout.decode().strip()
    print(again)
    check(again==f'ACCEPT_BRANCH 7x7 stock=10 target=P{p} turns_left={d} NO_WIN_WITHIN_BOUND records={count-1} line='+','.join(ids))
    expected={}
    for i in [*range(36),*range(64,100),*range(128,177)]:
        move=decode(i,p)
        try:replay(7,7,10,3-p,[*prefix,move],complete=False)
        except ValueError:continue
        expected[i]=move
    notices=checked.stderr.decode().splitlines()
    num=len(expected)
    check(notices[0]==f'AUDIT 7x7 stock=10 target=P{p} turns={d} sign=-1 total={num} prefix='+','.join(ids)+',',notices[0])
    check(notices[-1]==f'COVERED {num}/{num} missing=',notices[-1])
    table={}
    for line in notices[1:-1]:
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',line)
        check(m,line)
        q,pos,left,response=map(int,m.groups())
        check(q in expected and q not in table and 0<pos<count and left==num-1-len(table) and response>=0,line)
        answer=decode(response,p)
        replay(7,7,10,3-p,[*prefix,expected[q],answer],complete=False)
        table[q]=answer
    check(expected.keys()==table.keys())
    print('After',' '.join(prefix),len(table),'replies checked.',dict(Counter(table.values()).most_common()))
    return [(' '.join(prefix),f'P{p}',t,name,table[i]) for i,name in expected.items()]


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--verify',type=Path,default=Path('build/verify'))
    args.add_argument('--directory',type=Path,default=Path('certificates'))
    args.add_argument('--csv',type=Path)
    args.add_argument('--d2',action='store_true',help='check the two-move prefix d2 d2h')
    args.add_argument('--d5h',action='store_true',help='check after d6h d5h b6h')
    args.add_argument('--f1h',action='store_true',help='check after d6h f1h b6h')
    args.add_argument('--reply',choices=['d2h','b2v','c2v'],help='show the reply to a particular opening through ply 33')
    opt=args.parse_args()
    if sum(map(bool,[opt.d2,opt.d5h,opt.f1h,opt.reply]))>1:args.error('select just one prefix')
    allrows=[]
    cases=['7-7-10-33.d2'] if opt.d2 else ['7-7-10-36.d6h-d4v','7-7-10-33.d2-c3v']
    if opt.d5h:cases=['7-7-10-36.d6h-d5h']
    if opt.f1h:cases=['7-7-10-36.f1h-chain']
    if opt.reply:cases=['7-7-10-33.'+opt.reply]
    for key in cases:
        branch=next(item for item in inventory if item.key==key)
        allrows+=replies(opt.verify.resolve(),opt.directory/(key+('.live.qb' if opt.d2 or opt.d5h or opt.f1h or opt.reply else '.qb')),branch)
    if opt.csv:
        with opt.csv.open('w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(['prefix','attacker','denied_through_ply','attack','defense'])
            writer.writerows(allrows)
