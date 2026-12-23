#!/usr/bin/env python3
"""Compare all checkpoint bytes across worker counts and interrupted searches."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import os
import resource
import subprocess as sp
import re
import time

def manifest(cache):
    return {p.name:sha256(p.read_bytes()).digest() for p in cache.iterdir() if p.is_file()}

def scan(folder,w,h,k,mode,columns,stop,teams,filtered,pool,large):
    with TemporaryDirectory() as work:
        root=Path(work)
        sequential=root/'first'
        trial=root/'second'
        ref=sp.check_output([folder/'threshold',str(w),str(h),str(k),'1'],stderr=sp.DEVNULL)
        def run(cache,nt,end,interrupted=False,pack=filtered):
            boundary=root/(cache.name+'.op1')
            env=dict(os.environ,Q_SPARSE='1',Q_RUNS=str(pack),Q_REUSE_MIB='8',
                     Q_TEAM_FROM='1',Q_TEAMS=str(nt),Q_OPENING_TABLE=str(boundary),
                     OMP_WAIT_POLICY='PASSIVE',GOMP_SPINCOUNT='5')
            args=[w,h,k,2,cache,columns,2,mode,0,3,end,-1,4,pool,2,2]
            cmd=[folder/'sweep',*map(str,args)]
            if interrupted:
                # A deliberate process interruption only in this test's
                # freshly created temporary workspace. Wait until multiple
                # peer output blocks have been committed.
                process=sp.Popen(cmd,env=env,stdout=sp.PIPE,stderr=sp.PIPE)
                try:
                    while process.poll() is None:
                        p=cache/'position'
                        if p.is_file():
                            current=p.read_text().split()
                            if int(current[1])==2*k and int(current[2])>=6:
                                process.terminate()
                                process.communicate(timeout=10)
                                assert process.returncode<0
                                s=(cache/'position').read_text().split()
                                assert int(s[1])>=stop
                                print('interrupted at',*s[1:4],flush=True)
                                return
                        time.sleep(.002)
                    raise RuntimeError('test sweep finished before interruption')
                finally:
                    if process.poll() is None:process.terminate();process.wait()
            out=sp.run(cmd,env=env,capture_output=True)
            if out.returncode:raise RuntimeError(out.stderr.decode()[-1500:])
            if end:
                assert b'checkpoint after layer' in out.stderr
            else:
                assert out.stdout==ref,(out.stdout,ref)
                return boundary.read_bytes()
            return re.findall(rb'done .+? stored [0-9. ]+GB',out.stderr)

        base=run(sequential,1,stop)
        if large:run(trial,teams,stop,True)
        groups=run(trial,teams,stop)
        assert base==groups,(base,groups)
        a,b=manifest(sequential),manifest(trial)
        assert a==b,([key for key,v in b.items() if a.get(key)!=v][:6],set(a)-set(b))
        x=run(sequential,teams,0,pack=1-filtered)
        y=run(trial,1,0,pack=1-filtered)
        assert x==y
        print(f'PASS {w}x{h}/{k} {mode} teams={teams} layers through {stop} identical files={len(a)} OP1 bytes={len(x)}',flush=True)
        return len(a)

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--large',action='store_true')
    ns=parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    cases=[(4,4,3,'dual',1,4,2,1,-1,False),
           (4,4,3,'audit',1,4,3,0,0,False),
           (5,4,3,'fold',1,5,4,1,-1,False),
           (4,4,3,'plain',-1,4,2,1,-1,False)]
    if ns.large:
        cases += [(5,5,3,'dual',1,4,4,1,-1,True),
                  (6,6,2,'dual',1,3,3,1,1,True)]
    total=sum(scan(ns.bin,*c) for c in cases)
    print('PASS',len(cases),'games',total,'checkpoint files',sum(c[-1] for c in cases),'forced interruptions')

if __name__=='__main__':main()
