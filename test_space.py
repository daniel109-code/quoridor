#!/usr/bin/env python3
"""Force a space stop after individual and parallel commits, then restart."""
import os
from argparse import ArgumentParser
import subprocess as sp
from pathlib import Path
from tempfile import TemporaryDirectory
from test_teams import manifest

def run(folder):
    base={k:v for k,v in os.environ.items() if not k.startswith('Q_')}
    with TemporaryDirectory() as work:
        root=Path(work)
        def trial(path,teams,low,stop,order):
            flags=dict(base,Q_TOTAL='5',Q_SPARSE='1',Q_RUNS='1',Q_TEAM_FROM='0',Q_TEAMS=str(teams),
                Q_SEQUENTIAL=str(order),Q_RESERVE_MIB='2147483647' if low else '0',
                OMP_WAIT_POLICY='PASSIVE',GOMP_SPINCOUNT='5',
                Q_OPENING_TABLE=str(path.with_suffix('.op2')),Q_PAIR_TABLE=str(path.with_suffix('.pair')))
            cmd=[folder/'sweep','4','4','3','2',path,'1','2','dual','0','2',str(stop)]
            r=sp.run(cmd,env=flags,capture_output=True)
            if r.returncode!=(75 if low else 0):raise RuntimeError(r.returncode,r.stderr)
            if low and b'stopping at low space' not in r.stderr:raise ValueError(r.stderr)
            return r.stdout
        ref=root/'ref'
        trial(ref,1,False,4,0)
        files=manifest(ref)
        end=trial(ref,1,False,0,0)
        for k in (1,2,4):
            path=root/f'trial{k}'
            active=False
            for i in range(4):
                trial(path,k,True,0,1)
                layer,intro=map(int,(path/'position').read_text().split()[1:3])
                if layer!=5 or intro<=i:raise AssertionError((layer,intro))
                active|=intro>=3
            if not active:raise AssertionError('no multi-block section')
            trial(path,k,False,4,0)
            if manifest(path)!=files:raise AssertionError('checkpoint data differ')
            if trial(path,1,False,0,2)!=end:raise AssertionError('opening outcomes differ')
            for ext in ('.op2','.pair'):
                if path.with_suffix(ext).read_bytes()!=ref.with_suffix(ext).read_bytes():raise AssertionError(ext)
            print(k,'workers',len(files),'files and both opening tables matched after four space stops.')
        print('Space restart PASS')

if __name__=='__main__':
    args=ArgumentParser()
    args.add_argument('--bin',type=Path,default=Path('build'))
    run(args.parse_args().bin)
