#!/usr/bin/env python3
"""Check races and restricted defenses sharing a cache, using an independent verifier."""
from pathlib import Path
import argparse, re, resource, subprocess as sp
from branches import inventory

def check(ok,*args):
    if not ok:raise ValueError(*args)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bin',type=Path,default=Path('build/seven'))
    p.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    p.add_argument('--full',action='store_true')
    opt=p.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    cases={b.key:b for b in inventory}
    total=0
    for name in ['36.f4h','36.f3h']:
        b=cases['7-7-10-'+name]
        for mode in ([1,2,4,7] if opt.full else [7]):
            values=[]
            for flags in ([0,1,2,4,8,15,16,31] if opt.full else [0,2,15,31]):
                cmd=b.command(opt.bin)
                cmd[cmd.index('--sprint')+1]=str(mode)
                i=cmd.index('--line')
                cmd[i:i]=['--limit','650000','--pool',str(flags),'--pace','1200','--slack','1']
                out=sp.run(cmd,capture_output=True)
                stats=out.stderr.decode()
                check(out.returncode==0,name,mode,flags,stats[-250:])
                q=sp.run([opt.verify],input=out.stdout,capture_output=True)
                check(q.returncode==0 and re.fullmatch(b.expected(),q.stdout.decode().strip()),name,mode,flags,q.stdout,q.stderr)
                m=re.search(r'^counter-races (\d+)/(\d+) cost (\d+)',stats,re.M)
                check(m and int(m[1]) and int(m[1])<=int(m[2]),stats[-230:])
                n=int(re.search(r'^plies=30 .*?nodes=(\d+)',stats,re.M)[1])
                values.append((flags,n))
                total+=1
            print(name,'phase',mode,'visits by cache option',dict(values),flush=True)
    b=cases['7-7-10-36.f4h']
    cmd=b.command(opt.bin)
    cmd=cmd[:cmd.index('--sprint')]
    for args in [['--pool','1'],['--sprint','1','--pool','-1'],['--sprint','2','--pool','32'],['--pool']]:
        proc=sp.run(cmd+['--proof','-',*args],capture_output=True)
        check(proc.returncode and not proc.stdout,args)
    print(total,'accepted proofs, 4 invalid configurations rejected.',flush=True)
if __name__=='__main__':main()
