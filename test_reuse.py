#!/usr/bin/env python3
"""Measure defensive wall ordering, counting only accepted search results."""
import argparse
from pathlib import Path
import subprocess as sp
import tempfile
from test_delay import number, cpu

options=('--bits 19 --slots 384 --trim --narrow 6 --sibling --miss 18 --bulk 1 '
         '--exclude --bridge 7 --ahead 7 --plan 1 --mix 40 --quick 3')


def test(folder,checker,p,d,mode,variants=0):
    cmd=[folder/'stream','9','9','10',str(p),str(d),str(d),*options.split(),
         '--reuse-wall',str(mode),'--proof','-']
    if mode==31:cmd+=['--rebut','15']
    if variants:
        cmd[cmd.index('--narrow')+1]='9'
        cmd[cmd.index('--ahead')+1]='8'
        cmd+=['--threshold','9','--relay','15','--all-prior',str(variants-1)]
    with tempfile.TemporaryFile() as logs:
        elapsed=cpu()
        with sp.Popen(cmd,stdout=sp.PIPE,stderr=logs) as solver:
            with solver.stdout as source:
                result=sp.check_output([folder/checker],stdin=source)
            if solver.wait():raise RuntimeError('solver failed',cmd)
        elapsed=cpu()-elapsed
        logs.seek(0)
        data=logs.read()
    plies=2*d-2+p
    nodes=number(data,'nodes=')
    claims=number(data,'claims ')
    expected=f'ACCEPT 9x9 stock=10 target=P{p} plies={plies} NO_WIN_WITHIN_BOUND records={claims}'
    if result.decode().strip()!=expected:raise RuntimeError('verification failed',result)
    used=number(data,'probes ') if mode else 0
    if variants:mode=variants-1
    print(f'P{p} {plies:2d} {mode:2d} {nodes:11d} {claims:11d} {used:10d}  {elapsed:8.3f}  ACCEPT',flush=True)
    return nodes,claims


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--checker',default='verify')
    parser.add_argument('--large',action='store_true')
    parser.add_argument('--all-modes',action='store_true')
    parser.add_argument('--sets',action='store_true')
    args=parser.parse_args()
    if args.sets:
        print('Standard game. --reuse-wall 7 --narrow 9 --ahead 8 --threshold 9 --relay 15')
        print('P ply  M       nodes      claims     reused       CPU  result')
        for p,d in [(1,18),(2,19)]+([(2,20)] if args.large else []):
            for m in (0,15):test(args.bin,args.checker,p,d,7,m+1)
        raise SystemExit(0)
    pairs=[(1,17),(2,18),(2,19)]
    if args.large:pairs.append((1,18))
    modes=[0,7] if not args.all_modes else [0,1,7,31]
    print('stream 9 9 10 player d d',options,'--reuse-wall mode --proof -')
    print('Mode 31 also sets --rebut 15. CPU includes the independent checker.')
    print('P ply  M       nodes      claims     reused       CPU  result')
    for p,d in pairs:
        for mode in modes:
            test(args.bin,args.checker,p,d,mode)
