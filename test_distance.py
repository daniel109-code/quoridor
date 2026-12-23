#!/usr/bin/env python3
"""Compare disk-backed distances with both existing solvers, including checkpoint reuse."""
import os
import subprocess as sp
from argparse import ArgumentParser
from tempfile import TemporaryDirectory
from pathlib import Path
from article import read, values

def run(root, folder, args, suffix):
    table = root / ('result.'+suffix)
    with table.open('w') as stream:
        r = sp.run([folder/args[0],*map(str,args[1:])], stdout=stream, stderr=sp.PIPE,
                   text=True, env=dict(os.environ, OMP_WAIT_POLICY='PASSIVE', GOMP_SPINCOUNT='30'))
    if r.returncode:
        raise RuntimeError(f'{args}\n{r.stderr}')
    return table, r.stderr

def test(case,folder,codecs):
    with TemporaryDirectory() as work:
        root=Path(work)
        path,_=run(root,folder,['widex',*case,1],'txt')
        target=read(path,case)
        path,_=run(root,folder,['sweep',*case,2,root/'threshold',1,2,'dual',0,2,0,-1,1,-1,2,3],'wdl')
        if values(target)!=values(read(path,case)):
            raise ValueError(f'outcomes disagree in {case}')
        for i,codec in enumerate(codecs):
            base=['dsweep',*case,2,root/f'distance{i}',1,2]
            group=0 if i%2 else -1
            if case[2]>=1:
                _,log=run(root,folder,[*base,codec,2,group,1,1],'txt')
                if 'checkpoint after layer 2' not in log:
                    raise ValueError(f'missing checkpoint in {case}')
            path,log=run(root,folder,[*base,26-codec if codec in (1,9,25) else codec,0,group,2,1],'txt')
            if case[2]>=1 and 'resuming layer 1' not in log:
                raise ValueError(f'missed checkpoint in {case}')
            scores=read(path,case)
            if scores!=target:
                raise ValueError((case,codec,[(m,s,scores.get(m)) for m,s in target.items() if scores.get(m)!=s]))
        print('PASS',*case,len(target)-1,'openings, root',*target['root'],'codecs',*codecs,flush=True)
        return len(target)-1

if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--bin',type=Path,default=Path('build'))
    args.add_argument('--large',action='store_true')
    args.add_argument('--stress',action='store_true',help='also run the 35-square, three-wall comparisons with a multi-GB reference table')
    ns=args.parse_args()
    cases=[(2,3,1),(3,3,2),(4,3,3),(3,5,4),(5,5,2),(5,6,2),(6,6,2),(7,5,2),(4,7,3),
           (4,4,5),(8,4,2),(9,4,2),(8,3,3),(4,4,0),(6,6,1),(6,5,1)]
    if ns.large or ns.stress:
        cases += [(5,5,3),(4,4,10),(5,7,2),(4,6,3)]
    if ns.stress:
        cases += [(7,5,3),(5,7,3)]
    codecs=(9,25,1)
    count=sum(test(c,ns.bin,codecs) for c in cases)
    print(f'{len(cases)} games, {count} openings, {len(cases)*len(codecs)} distance sweeps, all matched')
