#!/usr/bin/env python3
"""Regenerate and independently check the 2,239 individual questions in third-wall.lines."""
import argparse
import csv
import hashlib
from pathlib import Path
import re
import shutil
import subprocess as sp
from tempfile import TemporaryDirectory
from replay import replay

root=Path('results')
inputs=Path('proof-inputs')
rounds=[('list-three',58000,2139),('list-threeb',1250000,92),('list-threec',8800000,7)]
result='7-7-5-60.'
last='d2 d6 d3 d5 c1h d4 d5 d3 d2v d2 a1h'
settings='--order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3'.split()

def require(p,*msg):
    if not p:raise ValueError(*msg)

def move(j):
    if j<0:return ''
    if j>=128:
        y,x=divmod(j-128,7)
        require(y<7)
        return chr(97+x)+str(7-y)
    y,x=divmod(j%64,6)
    require(y<6)
    return chr(97+x)+str(6-y)+('v' if j>=64 else 'h')
codes={move(i):i for i in [*range(36),*range(64,100),*range(128,177)]}

def write_queries(dest,lines):
    with dest.open('w') as f:
        print('QL1 7 7 5 2 1',len(lines),file=f)
        for t in lines:
            print(25,11,*(codes[x] for x in t.split()),file=f)

def run(opt,tmp,tag,limit,lines):
    key=result+tag
    positive=tag!='trapped'
    d,b,n=(30,18,32) if positive else (25,17,16)
    seed=tmp/'seed'
    hints=tmp/'hints'
    queries=tmp/'queries'
    stats=tmp/'stats'
    found=tmp/'found'
    cmd=[str(opt.engine),'7','7','5','2',str(d),str(d),'--bits',str(b),'--slots',str(n),*settings,
         '--stats','--hints',str(seed),'--proof','-','--limit',str(limit)]
    checker=[str(opt.verify)]
    if positive:
        write_queries(queries,lines)
        checker+=['--lookup',str(queries)]
        cmd+=['--positions',str(queries),'--positive','--loop','--escape','25000','--write-hints',str(hints),'--hint-cost','650']
        if tag=='list-threec':cmd+=['--scatter']
    else:
        require(lines==[last])
        checker+=['--watch-deny']
        cmd+=['--line',*last.split()]
    print('Rechecking',key,flush=True)
    digest=hashlib.sha256()
    with stats.open('wb') as log,found.open('wb') as matches:
        with sp.Popen(cmd,stdout=sp.PIPE,stderr=log) as solver:
            with sp.Popen(checker,stdin=sp.PIPE,stdout=sp.PIPE,stderr=matches) as judge:
                try:
                    for part in iter(lambda:solver.stdout.read(1<<18),b''):
                        digest.update(part)
                        judge.stdin.write(part)
                finally:
                    judge.stdin.close()
                    solver.stdout.close()
                verdict=judge.stdout.read()
    expected=3 if positive else 0
    require(solver.returncode==judge.returncode==expected,(solver.returncode,judge.returncode),stats.read_text()[-250:],found.read_text()[-250:])
    require(verdict==(root/('verify-'+key+'.log')).read_bytes(),verdict)
    require(digest.hexdigest()==(root/('proof-'+key+'.raw.sha256')).read_text().split()[0],key,digest.hexdigest())
    which='map-' if positive else 'coverage-'
    require(found.read_bytes()==(root/(which+key+'.log')).read_bytes(),key,'coverage')
    if positive:
        with hints.open('rb') as src,seed.open('ab') as extra:shutil.copyfileobj(src,extra)
    print('Matched proof digest and all coverage records',key,flush=True)

def read_pass(tag,lines,count):
    key=result+tag
    report=(root/('verify-'+key+'.log')).read_text().strip()
    match=re.fullmatch(r'INCOMPLETE records=(\d+)',report)
    require(match,key)
    n=int(match[1])
    messages=(root/('map-'+key+'.log')).read_text().splitlines()
    require(messages[0]==f'REQUESTS 7x7 stock=5 target=P2 sign=1 total={len(lines)}')
    solved={}
    old=0
    for row in messages[1:-1]:
        m=re.fullmatch(r'FOUND (\d+) records=(\d+) bound=(\d+) reply=(-?\d+)',row)
        require(m,row)
        idx,num,d,j=map(int,m.groups())
        require(0<num<=n and old<=num and 0<d<=25 and idx<len(lines),row)
        t=lines[idx]
        require(t not in solved,t)
        reply=move(j)
        if reply:replay(7,7,5,2,t.split()+[reply],complete=len(reply)==2 and reply[-1]=='1')
        solved[t]=('yes',reply,10+2*d,key,num)
        old=num
    require(len(solved)==count and messages[-1]==f'MATCHED {count}/{len(lines)}')
    print(tag,count,'of',len(lines),'checked by',n,'claims')
    return solved

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rebuild',action='store_true')
    p.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    p.add_argument('--verify',type=Path,default=Path('build/verify'))
    p.add_argument('--csv',type=Path)
    opt=p.parse_args()
    lines=(inputs/'third-wall.lines').read_text().splitlines()
    require(len(lines)==len(set(lines))==2239)
    for t in lines:
        words=t.split()
        require(len(words)==11 and sum(len(x)==3 for x in words[::2])==3 and all(len(x)==2 for x in words[1::2]))
        replay(7,7,5,2,words,complete=False)
    left=lines
    result_rows={}
    with TemporaryDirectory() as work:
        tmp=Path(work)
        if opt.rebuild:shutil.copyfile(inputs/'third-wall.hints',tmp/'seed')
        for tag,limit,count in rounds:
            if opt.rebuild:run(opt,tmp,tag,limit,left)
            hit=read_pass(tag,left,count)
            result_rows.update(hit)
            left=[t for t in left if t not in hit]
        require(left==[last],left)
        if opt.rebuild:run(opt,tmp,'trapped',36000000,left)
        key=result+'trapped'
        encoded=','.join(str(codes[j]) for j in last.split())
        v=(root/('verify-'+key+'.log')).read_text().strip()
        require(v==f'ACCEPT_BRANCH 7x7 stock=5 target=P2 turns_left=25 NO_WIN_WITHIN_BOUND records=491175 line={encoded}')
        result_rows[last]=('no','','',key,491175)
    require(len(result_rows)==len(lines))
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('first_11_plies P2_forces_by_60 P2_reply_if_reported proven_upper_ply run record'.split())
            for key in lines:w.writerow([key,*result_rows[key]])
    print('P2 forces a win by ply 60 after 2,238 histories and cannot force it by then after the following history.')
    print(last)
    print('Verified new streams.' if opt.rebuild else 'Read saved receipts. Use --rebuild to regenerate and check the proofs.')
if __name__=='__main__':main()
