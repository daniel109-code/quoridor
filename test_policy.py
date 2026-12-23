#!/usr/bin/env python3
"""Compare table-derived policies to small full graphs and reject broken files."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess as sp
import os
from validate import solve
from replay import parse, replay

def require(test, *args):
    if not test:raise RuntimeError(*args)

def run(cmd, ok=True, data=None, **extra):
    result=sp.run(list(map(str,cmd)),input=data,stdout=sp.PIPE,stderr=sp.PIPE,
                  env={**os.environ,**extra})
    require((result.returncode==0)==ok and result.returncode>=0, cmd, result.stderr[-500:])
    return result.stdout

def test(b, folder):
    checked=nodes=moves=policies=bad=damaged=0
    cases=[(2,3,0),(2,3,1),(3,3,0),(3,3,1),(3,3,2),(4,3,1),(3,4,1),
           (4,4,0),(4,4,1),(5,3,1),(5,5,0),(5,5,1),(5,5,2),(4,4,5)]
    for w,h,k in cases:
        args=[w,h,k]
        dest=folder/f'{w}-{h}-{k}'
        table=run([b/'pack/exact',*args,1],Q_KEEP=str(dest))
        require(table==run([b/'exact',*args,1]),'compressed table',args)
        run([b/'pack/exact',*args,1],ok=False,Q_KEEP=str(dest))
        result={a:(p,int(v)) for a,p,v in (s.split() for s in table.decode().splitlines()[1:])}
        if k<=1 or w==h==3:
            graph,_,openings,results,dist,_=solve(w,h,k,k)
            nodes+=len(graph);moves+=len(openings);checked+=1
            require(set(result)==set(openings)|{'root'},'openings',args)
            for name,j in dict(root=0,**openings).items():
                r=(-1 if j else 1)*results[j]
                expected=({0:'D',1:'P1',-1:'P2'}[r],dist[j]+int(bool(j)) if r else -1)
                require(expected==result[name],args,name,expected,result[name])
        winner,plies=result['root']
        require(winner!='D','a decisive example required')
        for s in [1,-1]:
            cmd=[b/'policy',*args,dest,s,8,0]
            line=dest/f'trace.{s}'
            data=run(cmd,Q_LINE=str(line))
            head,body=data.split(b'\n',1)
            t=(plies+1)//2-int(s<0)
            require(head.decode()==f'QPC1 {w} {h} {k} {winner[1]} {s} {t}',head)
            check=[b/'checkplan']
            result=run(check,data=data)
            require(b'ACCEPT_POLICY' in result and f'records={len(body)//2} '.encode() in result,result)
            trace=parse(line.read_text())
            require(trace[:4]==(w,h,k,int(winner[1])) and len(trace[-1])==plies,trace)
            replay(*trace)
            policies+=1
            # Neither a shorter claimed win nor a stronger denial can hold.
            corrupt=[data+b'\0',data[:-1],head+b' extra\n'+body,
                     head.rsplit(b' ',1)[0]+b' '+str(t-s).encode()+b'\n'+body,
                     head.replace(b'QPC1',b'QPC2')+b'\n'+body,
                     f'QPC1 {w} {h} {k} {winner[1]} 0 {t}\n'.encode()+body]
            if body:
                for offset in sorted({0,len(body)//4*2,len(body)-2}):
                    for pair in [b'\0'+body[offset+1:offset+2],body[offset:offset+1]+b'\xfe']:
                        corrupt.append(head+b'\n'+body[:offset]+pair+body[offset+2:])
                if s==1:
                    corrupt.append(head+b'\n'+body[:1]+b'\xff'+body[2:])
            for broken in corrupt:
                run(check,False,broken);bad+=1
        tablefile=dest/'0.zst'
        content=tablefile.read_bytes()
        tablefile.write_bytes(content[:-1]+bytes([content[-1]^1]))
        run([b/'policy',*args,dest,1,8,0],False)
        damaged+=1
        print(f'PASS {w}x{h}/{k} {winner} in {plies}',flush=True)
    print(f'{checked} full graphs, {nodes} reachable positions, {moves} openings, '
          f'{policies} policies and lines, {bad} invalid policies and {damaged} bad tables rejected.')

if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--bin',type=Path,default=Path('build'))
    with TemporaryDirectory() as work:test(args.parse_args().bin,Path(work))
