#!/usr/bin/env python3
"""Check that folding adjacent tables preserves policy records and example lines."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from test_policy import require,run


def test(b,policy,large):
    games=reads=corrupt=total=0
    cases=[(3,3,2,None),(4,3,3,None),(4,4,3,None),
           (3,3,3,4),(3,4,2,2),(4,3,2,3),(4,4,2,3),(5,3,2,4)]
    if large:cases.extend([(5,4,2,None),(4,5,3,4),(5,5,3,4)])
    for w,h,k,t in cases:
        args=w,h,k
        with TemporaryDirectory() as folder:
            dest=Path(folder)/'archive'
            batch=[] if t is None else ['--total',t]
            data=run([b/'pack/exact',*args,1,*batch],Q_KEEP=str(dest)).decode()
            sections=[f'{k} {k}\n'+data.split('\n',1)[1]] if t is None else data.split('\nstocks ')[1:]
            for rows in sections:
                a,z=map(int,rows.splitlines()[0].split())
                funds=[] if t is None else ['--stocks',a,z]
                games+=1
                for sign in (-1,1):
                    cmd=[policy,*args,dest,sign,8,0,*funds]
                    draw='root D ' in rows
                    out=[]
                    for mode in ('0','1','2'):
                        line=Path(folder)/f'{a}-{sign}-{mode}'
                        content=run(cmd,Q_HALF=mode,Q_LINE=str(line),ok=not draw)
                        if not draw:out.append((content,line.read_bytes()))
                    if draw:continue
                    require(out[0]==out[1]==out[2],'folded output differs',cmd)
                    answer=run([b/'checkplan'],data=content)
                    require(answer.startswith(b'ACCEPT_POLICY'),answer)
                    reads+=1
                    total+=len(content.split(b'\n',1)[1])//2
            largest=max(dest.glob('*.zst'),key=lambda p:p.stat().st_size)
            saved=largest.read_bytes()
            for payload in [saved[:-1],saved+b'x',saved[:-1]+bytes([saved[-1]^128])]:
                largest.write_bytes(payload)
                require(len(payload)>0,'no input')
                run(cmd,Q_HALF='1',ok=False)
                corrupt+=1
            print(f'{args} total {t} PASS',flush=True)
    print(f'{games} games, {reads} checked policies, {total} records, {corrupt} broken tables rejected. All policies and lines identical in all three modes.')


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--bin',type=Path,default=Path('build'))
    ap.add_argument('--policy',type=Path)
    ap.add_argument('--large',action='store_true')
    a=ap.parse_args()
    test(a.bin,a.policy or a.bin/'policy',a.large)
