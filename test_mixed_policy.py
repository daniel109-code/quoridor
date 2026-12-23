#!/usr/bin/env python3
"""Check policies for unequal stocks against explicit reachable positions."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from validate import solve
from test_policy import run, require
from replay import parse, replay


def main(b, folder):
    checked=nodes=moves=policies=bad=draws=0
    for w,h,k in [(3,3,3),(4,3,1),(3,4,1),(4,4,1)]:
        for total in range(2*k+1):
            args=[w,h,k]
            dest=folder/f'{w}-{h}-{k}-{total}'
            cmd=[*args,1,'--total',total]
            text=run([b/'pack/exact',*cmd],Q_KEEP=str(dest))
            require(text==run([b/'exact',*cmd]),'table mismatch',args,total)
            run([b/'pack/exact',*cmd],ok=False,Q_KEEP=str(dest))
            cases=text.decode().split('\nstocks ')[1:]
            require(len(cases)==min(k,total)-max(0,total-k)+1,'allocation count',args,total)
            for block in cases:
                head,*rows=block.splitlines()
                a,z=map(int,head.split())
                result={name:(p,int(v)) for name,p,v in (s.split() for s in rows)}
                require(a+z==total and min(a,z)>=0 and max(a,z)<=k,'stocks',head)
                graph,_,openings,results,dist,_=solve(w,h,a,z)
                nodes+=len(graph);moves+=len(openings);checked+=1
                require(set(result)==set(openings)|{'root'},'openings',args)
                for name,j in dict(root=0,**openings).items():
                    r=(-1 if j else 1)*results[j]
                    expected=({0:'D',1:'P1',-1:'P2'}[r],dist[j]+int(bool(j)) if r else -1)
                    require(expected==result[name],args,name,expected,result[name])
                winner,plies=result['root']
                if winner=='D':
                    draws+=1
                    continue
                for s in (1,-1):
                    cmd=[b/'policy',*args,dest,s,8,0,'--stocks',a,z]
                    line=dest/f'trace.{a}.{s}'
                    data=run(cmd,Q_LINE=str(line))
                    first,body=data.split(b'\n',1)
                    t=(plies+1)//2-int(s<0)
                    prefix=f'QPC2 {w} {h} '
                    require(first.decode()==f'{prefix}{a} {z} {winner[1]} {s} {t}',first)
                    answer=run([b/'checkplan'],data=data)
                    require(b'ACCEPT_POLICY' in answer and f'stocks={a},{z} '.encode() in answer
                            and f'records={len(body)//2} '.encode() in answer,answer)
                    trace=parse(line.read_text())
                    require(trace[:4]==(w,h,(a,z),int(winner[1])) and len(trace[-1])==plies,trace)
                    replay(*trace)
                    policies+=1
                    faults=[data+b'\0',first+b' extra\n'+body,
                            first.rsplit(b' ',1)[0]+b' '+str(t-s).encode()+b'\n'+body,
                            first.replace(b'QPC2',b'QPC1')+b'\n'+body]
                    for u,v in ((-1,z),(a,-1),(a,31),(31,z)):
                        faults.append(f'{prefix}{u} {v} {winner[1]} {s} {t}\n'.encode()+body)
                    if body:
                        faults.extend((data[:-1],first+b'\n\0'+body[1:],first+b'\n'+body[:1]+b'\xfe'+body[2:]))
                    for broken in faults:
                        run([b/'checkplan'],False,broken);bad+=1
                print(f'PASS {w}x{h}/{a},{z} {winner} in {plies}',flush=True)
    print(f'{checked} full graphs, {nodes} reachable positions, {moves} openings, '
          f'{policies} policies and lines, {draws} draws skipped, {bad} invalid policies rejected.')


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--bin',type=Path,default=Path('build'))
    with TemporaryDirectory() as work:main(args.parse_args().bin,Path(work))
