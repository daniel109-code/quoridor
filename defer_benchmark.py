#!/usr/bin/env python3
"""Measure proof buffering on a fixed five-wall case. No raw proofs saved."""
from pathlib import Path
import argparse, re, hashlib, subprocess as sp, sys
from tempfile import TemporaryDirectory
from branches import inventory
from test_subset import check

def measured(cmd,out,**kwargs):
    # The short runner reports child user CPU only, one file for each process.
    driver="""import subprocess as sp,resource,sys
x=sp.run(sys.argv[2:])
with open(sys.argv[1],'w') as f:print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime,file=f)
sys.exit(x.returncode)"""
    return sp.Popen([sys.executable,'-c',driver,str(out),*cmd],**kwargs)

def trial(engine,verifier,case,mib):
    cmd=case.command(Path('build'))
    cmd[0]=engine
    if mib:cmd[7:7]=['--defer-mib',str(mib)]
    sha=hashlib.sha256()
    size=0
    with TemporaryDirectory() as d:
        folder=Path(d)
        with (folder/'search').open('wb') as log:
            with measured(cmd,folder/'cpu',stdout=sp.PIPE,stderr=log) as solver:
                with measured([verifier,'--watch-win'],folder/'verify_cpu',stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE) as checker:
                    for part in iter(lambda:solver.stdout.read(1<<18),b''):
                        size+=len(part)
                        sha.update(part)
                        checker.stdin.write(part)
                    checker.stdin.close()
                    receipt=checker.stdout.read().decode().strip()
                    answers=checker.stderr.read().decode()
                    check(solver.wait()==0 and checker.wait()==0)
        timing=[float((folder/f).read_text()) for f in ('cpu','verify_cpu')]
        search=(folder/'search').read_text()
    match=re.fullmatch(case.expected(),receipt)
    check(match and answers.endswith('COVERED 69/69 missing=\n'),receipt)
    moves={int(i):int(j) for i,j in re.findall(r'COVER (\d+) records=\d+ remaining=\d+ reply=(-?\d+)',answers)}
    check(len(moves)==69)
    if not mib:check(sha.hexdigest()==case.digest())
    visits=int(re.search(r'^ALL 69 in (\d+) nodes',search,re.M)[1])
    print(mib,visits,match[1],size,*[f'{t:.3f}' for t in [*timing,sum(timing)]],sha.hexdigest(),flush=True)
    return visits,int(match[1]),size

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    p.add_argument('--verify',type=Path,default=Path('build/verify'))
    p.add_argument('--mib',type=int,nargs='+',default=[0,1,64,384])
    args=p.parse_args()
    example,=[b for b in inventory if b.key=='7-7-5-60.c1v-hold-d6h']
    print(example.line,'P2 wins by turn 60 against all 69 legal replies.')
    print('MiB visits records bytes solver_user_s verifier_user_s sum_user_s sha256',flush=True)
    result=[trial(args.engine,args.verify,example,mib) for mib in args.mib]
    check(len(set(n for n,_,_ in result))==1)
    if args.mib==[0,1,64,384]:
        check(all(a[1]>b[1] and a[2]>b[2] for a,b in zip(result,result[1:])))
        check(result[-1][1]==2306058)
