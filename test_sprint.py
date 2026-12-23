#!/usr/bin/env python3
"""Measure switching from wall-only defenses to a short unrestricted race."""
import argparse
import hashlib
from pathlib import Path
import re
import resource
import subprocess as sp
import tempfile
from branches import inventory


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--verify',type=Path)
    parser.add_argument('--full',action='store_true')
    opt=parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    verifier=opt.verify or opt.bin/'verify'
    cases={b.key:b for b in inventory}
    for trial in ['36.f4h','36.f3h']:
        b=cases['7-7-10-'+trial]
        for mode in ([0,1,2,4,7] if opt.full else [0,1]):
            cmd=b.command(opt.bin)
            cmd[cmd.index('--sprint')+1]=str(mode)
            i=cmd.index('--line')
            cmd[i:i]=['--limit','5200000']
            if mode==7:cmd[i:i]=['--slack','1','--pace','1500']
            with tempfile.TemporaryFile() as output:
                proc=sp.run(cmd,stdout=output,stderr=sp.PIPE)
                log=proc.stderr.decode()
                nodes=int(re.search(r'^plies=30 .*?nodes=(\d+)',log,re.M)[1])
                output.seek(0)
                check=sp.run([verifier],stdin=output,capture_output=True)
                answer=check.stdout.decode().strip()
                summary=re.search(r'^counter-races (\d+)/(\d+) cost (\d+)',log,re.M)
                if mode and not summary:raise AssertionError(log[-500:])
                print(trial,'mode',mode,'visits',nodes,summary[0] if summary else 'no races',flush=True)
                if mode==0:
                    if not (proc.returncode and 'UNKNOWN' in log and check.returncode and b'REJECT' in check.stderr):
                        raise AssertionError((log[-500:],answer,check.stderr))
                    print('Incomplete proof rejected',flush=True)
                    continue
                if proc.returncode or check.returncode or not re.fullmatch(b.expected(),answer):
                    raise AssertionError((log[-500:],answer,check.stderr))
                if mode==1:
                    output.seek(0)
                    if hashlib.sha256(output.read()).hexdigest()!=b.digest():
                        raise AssertionError('Changed proof')
                print(answer,flush=True)
    b=cases['7-7-10-36.f4h']
    cmd=b.command(opt.bin)
    cmd=cmd[:cmd.index('--hints')]
    bad=[['--sprint','8'],['--pace','0'],['--slack','-1'],['--race-min','10'],
         ['--margin','121'],['--race-max','32'],['--narrow','-1']]
    for flags in bad:
        result=sp.run(cmd+flags,stdout=sp.DEVNULL,stderr=sp.PIPE)
        if not result.returncode:raise AssertionError(flags)
    print('Rejected',len(bad),'invalid parameter sets')


if __name__=='__main__':main()
