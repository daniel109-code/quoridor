#!/usr/bin/env python3
"""Exercise paired layers, single-wall fixed points and complete small-game graphs."""
from argparse import ArgumentParser
import os
from pathlib import Path
import tempfile
import subprocess as sp
from pairwalls import Pairs,require
from validate import solve


def test(sweep,large=False):
    cases=[(3,3,2,2),(3,3,2,3),(3,3,3,4),(3,3,3,6),(4,3,2,3),(3,4,2,4),
           (4,4,2,2),(4,4,2,3)]
    if large:cases.extend([(5,4,3,4),(4,5,4,4),(5,5,3,4),(6,6,10,3)])
    base={k:v for k,v in os.environ.items() if not k.startswith('Q_')}
    total_graphs=reachable=verified=calls=rejected=0
    for w,h,k,t in cases:
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            op=d/'input.op2'
            pair=d/'data.pair'
            def call(opts,where,codec='dual',stop=0):
                p=sp.run([sweep,*map(str,(w,h,k,2,where,1,1,codec,0,1,stop))],env=opts,capture_output=True)
                require(not p.returncode,p.returncode,p.stderr[-500:])
                return p.stdout
            env=dict(base,Q_TOTAL=str(t),Q_PAIR_TABLE=str(pair),Q_OPENING_TABLE=str(op),
                     Q_TEAMS='2',Q_TEAM_FROM='0',OMP_WAIT_POLICY='PASSIVE')
            expect=call(env,d/'ordinary','plain')
            reference=pair.read_bytes()
            single=op.read_bytes()
            table=Pairs(pair)
            verified+=table.check(op)
            for i,codec in enumerate(['dual','audit','fold']):
                opts=dict(env,Q_SEQUENTIAL=str(i),Q_SPARSE='1',Q_RUNS='1')
                folder=d/codec
                pair.unlink()
                call(opts,folder,codec,2)
                require(reference==pair.read_bytes(),codec)
                pair.unlink()
                call(dict(opts,Q_PAIRS_ONLY='1'),folder,codec)
                require(reference==pair.read_bytes(),codec,'archive')
                score=call(opts,folder,codec)
                require(expect==score and op.read_bytes()==single,codec,'restart')
                calls+=3
            if w*h<=16:
                for a in range(max(t-k,0),min(t,k)+1):
                    states,_,_,status,_,_=solve(w,h,a,t-a)
                    total_graphs+=1
                    for j,(p,q,u,v,turn,walls) in enumerate(states):
                        if len(walls)!=2 or p[1]==h-1 or not q[1]:continue
                        x,y=walls
                        score=table.outcome(p,q,x,y,not turn,u)
                        want='D' if not status[j] else ('P2' if (status[j]>0)==turn else 'P1')
                        require(score==want,p,q,x,y,turn,u,v,score,want)
                        reachable+=1
            r=reference.index(b'\n')+1
            for data in [reference[:-1],reference+b'!',reference.replace(b'PAIR1',b'PAIR2',1),
                         reference[:r]+b'\xff'+reference[r+1:],
                         reference[:r+2]+b'\xe1'+reference[r+3:]]:
                pair.write_bytes(data)
                try:Pairs(pair)
                except ValueError:rejected+=1
                else:raise ValueError('bad pair file accepted')
            op.write_bytes(single[:-1])
            try:table.check(op)
            except ValueError:rejected+=1
            else:raise ValueError('bad one-wall file accepted')
            print(f'PASS {w}x{h} cap={k} total={t}, {len(table.scores)//2} compatible pairs',flush=True)
    print(f'{calls} dump and restart calls. {verified:,} one-wall positions. '
          f'{reachable:,} two-wall positions from {total_graphs} full games. {rejected} malformed files rejected.')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--large',action='store_true')
    args=parser.parse_args()
    test(args.bin/'sweep',args.large)
