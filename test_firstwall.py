#!/usr/bin/env python3
"""Compare the first-wall policy and conditional line with separate computations."""
import argparse
from pathlib import Path
import tempfile
import subprocess as sp
import os
import gc
import hashlib

from firstwall import adjacency, solve_phase, load
from validate import solve
from replay import parse, replay


def graphs(folder):
    total=checked=0
    for w,h,k in [(3,3,1),(3,3,2),(4,3,1),(4,4,1),(5,5,1),(6,6,1)]:
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'result.op1'
            sp.run([folder/'sweep',str(w),str(h),str(k),'1',tmp,'1','1','dual'],
                   env=dict(os.environ,Q_OPENING_TABLE=str(path)),
                   stdout=sp.DEVNULL,stderr=sp.DEVNULL,check=True)
            get,*_=load(path)
            dims,start,states=adjacency(path)
            assert dims==(w,h,k)
            for ban in ([0,1,2] if w<6 else [0]):
                result,_,_=solve_phase(states,'P'+str(ban) if ban else None)
                queue,_,_,status,_,_=solve(w,h,k,k,forbid_first=ban)
                count=0
                for item,win in zip(queue,status):
                    p,q,a,b,t,placed=item
                    if p[1]==h-1 or q[1]==0 or len(placed)>1:
                        continue
                    actual='D' if not win else 'P'+str(1+t if win>0 else 2-t)
                    if placed:
                        name,=placed
                        score,_=get(p,q,not t,name,a==k-1)
                    else:
                        score=result[p,q,not t]
                    assert actual==score,(w,h,k,ban,item,actual,score)
                    count+=1
                print(f'{w}x{h}/{k} ban={ban} reachable {len(queue)} compared {count} opening positions')
                checked+=count
                total+=len(queue)
                del queue,status,_
                gc.collect()
    print('PASS first-wall rules on',total,'reachable states and',checked,'initial-phase comparisons')


def check_pair(folder,regenerate=False):
    data=[]
    for d in (6,7):
        ply=2*d+5
        key=f'6-6-5-{ply}.wall'
        compact=sp.check_output(['zstd','-qdc',f'certificates/{key}.qb.zst'])
        verdict=sp.check_output([folder/'verify'],input=compact)
        assert verdict==Path('results',f'verify-{key}.compact.log').read_bytes()
        assert verdict.startswith(f'ACCEPT_BRANCH 6x6 stock=5 target=P1 turns_left={d} '.encode())
        assert (b' NO_WIN_WITHIN_BOUND ' in verdict)==(d==6)
        assert verdict.endswith(b' line=137,155,143,149,155,22\n')
        data.append(compact)
        print(verdict.decode().rstrip())
        if regenerate:
            args=['--positive','--loop','--escape','25000'] if d==7 else []
            options=('--bits 19 --slots 32 --order --forward-hints --local --shift '
                     '--sibling --trim --exclude --bulk 1 --trim-steps --trim-routes '
                     '--bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3').split()
            raw=sp.check_output([folder/'streamwide','6','6','5','1',str(d),str(d),*options,*args,
                   '--proof','-','--line','d2','d5','d3','d4','d5','c5h'],stderr=sp.DEVNULL)
            receipt=sp.check_output([folder/'verify'],input=raw)
            assert receipt==Path('results',f'verify-{key}.log').read_bytes()
            assert hashlib.sha256(raw).hexdigest()==Path('results',f'proof-{key}.raw.sha256').read_text().split()[0]
            print('Regenerated',key)
    def line(*chunks):
        return sp.run([folder/'variation'],input=b''.join(chunks),capture_output=True)
    path=line(*data)
    assert path.returncode==0 and path.stdout==Path('results/6-6-5.wall.moves').read_bytes(),path
    w,h,k,winner,moves=parse(path.stdout.decode())
    assert (w,h,k,winner,len(moves))==(6,6,5,1,19)
    assert moves[:7]=='d2 d5 d3 d4 d5 c5h c4h'.split()
    assert replay(w,h,k,winner,moves)==(6,1)
    bad=data[0].replace(b'137 155',b'137 154',1)
    assert bad!=data[0] and line(bad,data[1]).returncode!=0
    assert line(*data[::-1]).returncode!=0
    print('PASS exact 13-ply continuation after 6 specified plies and mismatched-pair rejection')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--regenerate',action='store_true')
    parser.add_argument('--graphs',action='store_true')
    args=parser.parse_args()
    check_pair(args.bin,args.regenerate)
    if args.graphs:
        graphs(args.bin)
