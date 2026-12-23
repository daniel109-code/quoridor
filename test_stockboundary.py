#!/usr/bin/env python3
"""Compare on-disk stock splits with two in-memory solvers."""
from argparse import ArgumentParser
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile,os
import subprocess as sp
from stockboundary import check_root,read_totals
from boundary import check_root as check_equal
from article import values


def run(cmd,env,good=True):
    p=sp.run(list(map(str,cmd)),env=env,capture_output=True)
    if (p.returncode==0)!=good:raise RuntimeError(f'{cmd} exit {p.returncode} {p.stderr[-1000:]}')
    return p


def test(sweep,exact,threshold,large):
    quiet=StringIO()
    env={k:v for k,v in os.environ.items() if not k.startswith('Q_')}
    env.update(OMP_WAIT_POLICY='PASSIVE',GOMP_SPINCOUNT='5')
    starts=moves=projections=stops=rejects=count=0
    cases=[(w,h,k,t) for w,h,k in [(3,3,3),(4,3,3),(3,4,4)] for t in range(2*k+1)]
    cases.extend([(4,4,10,12),(4,4,10,15),(4,4,10,20),(5,3,6,6),(3,5,7,9),(5,4,3,4),(4,5,3,5)])
    if large:cases.extend([(5,4,7,8),(4,5,10,12),(5,5,4,6),(6,6,10,3)])
    for i,(w,h,k,t) in enumerate(cases):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)
            args=w,h,k,1,'--total',t
            one=run([threshold,*args],env)
            two=run([exact if w*h<=32 else exact.with_name("widex"),*args],env)
            (p/'r.txt').write_bytes(two.stdout)
            target=read_totals(p/'r.txt',w,h,k,t)
            projected=None
            if t and t%2==0 and 2*(t//2)<=(w-1)*(h-1):
                projected=p/'out'
                base=projected/f'{w}-{h}-{t//2}'
                equal=run([sweep,w,h,t//2,1,p/'base',1,1,'dual'],dict(env,Q_OPENING_TABLE=str(p/'base.op1')))
            for j,mode in enumerate(('dual','plain','fold','audit')):
                opts=dict(env,Q_TOTAL=str(t),Q_RUNS=str(j%2),Q_TEAMS=str(1+i%3),Q_TEAM_FROM='0',Q_REUSE_MIB='4')
                if t:opts['Q_OPENING_TABLE']=str(p/'result.op2')
                args=[sweep,w,h,k,2,p/mode,1,1,mode,0,2,0,-1,(i+j)%5,-1,2,2]
                first=b""
                if j==0 and t>=2 and t<2*k:
                    resume=list(args)
                    resume[11]=min(t,(w-1)*(h-1))
                    first=run(resume,opts).stderr
                    run(args,dict(opts,Q_TOTAL=str(t+1)),False)
                    rejects+=1;stops+=1
                trial=run(args,opts)
                assert trial.stdout==one.stdout,(w,h,k,t,mode)
                (p/'result.wdl').write_bytes(trial.stdout)
                (p/'result.wlog').write_bytes(first+trial.stderr)
                if t:
                    with redirect_stdout(quiet):
                        out=check_root(p/'result.op2',write=projected if j==0 else None)
                else:out=read_totals(p/'result.wdl',w,h,k,t)
                for key in target:
                    assert values(out[key])==values(target[key])
                if j==0:
                    starts+=len(target)
                    moves+=sum(len(s)-1 for s in target.values())
                count+=1
                if projected and j==0:
                    assert base.with_suffix('.wdl').read_bytes()==equal.stdout
                    assert base.with_suffix('.op1').read_bytes()==(p/'base.op1').read_bytes()
                    with redirect_stdout(quiet):check_equal(base.with_suffix('.op1'),base.with_suffix('.wdl'))
                    projections+=1
            if i==0:
                for tbad in ['-1','7','garbage','','1x']:
                    run(args,dict(opts,Q_TOTAL=tbad),False)
                    rejects+=1
        print(f'{w}x{h} cap {k} total {t} PASS',flush=True)
    print(f'{count} sweeps in four storage modes, {len(cases)} combinations, {starts} starts, {moves} openings, {projections} equal projections, {stops} restarts, {rejects} invalid requests rejected. PASS')


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('--bin',type=Path,default=Path('build'))
    ap.add_argument('--sweep',type=Path)
    ap.add_argument('--large',action='store_true')
    a=ap.parse_args()
    test(a.sweep or a.bin/'sweep',a.bin/'exact',a.bin/'threshold',a.large)
