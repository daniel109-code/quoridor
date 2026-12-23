#!/usr/bin/env python3
"""Regenerate short 7x7 proofs using two different kinds of defensive move."""
from argparse import ArgumentParser
from pathlib import Path
import tempfile
import subprocess as sp
import re
import hashlib

def require(t,*messages):
    if not t:raise AssertionError(*messages)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--full',action='store_true',help='also regenerate both c6v proofs')
    parser.add_argument('--verify',type=Path)
    opt=parser.parse_args()
    modes={'direct':['--pivot'],'side':['--pivot-last','9'],
           'setup':['--setup','2','--setup-first','2','--setup-last','6']}
    flags=('--trim --narrow 16 --sibling --miss 18 --bulk 1 --exclude --bridge 7 --plan 1 '
           '--mix 40 --reuse-wall 7 --relay 15 --colors 7 --refuge 15 --all-prior 15 '
           '--ahead 8 --threshold 9 --quick 7 --stats --proof -').split()
    verify=opt.verify or opt.bin/'verify'
    cases=[(1,14,18,144,['c6v','d1h','e2v'],'96,3,74')]
    if opt.full:cases.append((2,15,19,184,['c6v'],'96'))
    for display,d,bits,slots,line,raw in cases:
        for name,extra in modes.items():
            if name=='direct' and d==15:continue
            cmd=[opt.bin/'stream','7','7','10','1',str(d),str(d),'--bits',str(bits),'--slots',str(slots),
                 *flags,'--display',str(display),*extra]
            if d==15:cmd+=['--hints',f'hints/7-7-10-31.c6v.{name}.hints']
            cmd+=['--limit','7000000','--line',*line]
            with tempfile.TemporaryFile() as output:
                result=sp.run(cmd,stdout=output,stderr=sp.PIPE)
                log=result.stderr.decode()
                nodes=int(re.search(r'^plies=\d+ .*? nodes=(\d+)',log,re.M)[1])
                output.seek(0)
                if name=='direct':
                    require('UNKNOWN nodes=' in log,log[-600:])
                    check=sp.run([verify],stdin=output,capture_output=True)
                    require(check.returncode!=0 and b'REJECT' in check.stderr)
                    print(name,nodes,'nodes. No claim.')
                    continue
                require(result.returncode==0 and ('move=b1h' if d==14 else 'move=d1h') in log,log[-600:])
                check=sp.run([verify],stdin=output,capture_output=True,check=True)
                accepted=check.stdout.decode().strip()
                expect=f'ACCEPT_BRANCH 7x7 stock=10 target=P1 turns_left={d} NO_WIN_WITHIN_BOUND records='
                require(re.fullmatch(expect+r'\d+ line='+raw,accepted),accepted)
                if d==15:
                    output.seek(0)
                    sha=hashlib.sha256()
                    for block in iter(lambda:output.read(1<<20),b''):sha.update(block)
                    expected=Path(f'results/proof-7-7-10-31.c6v.{name}.checked.raw.sha256')
                    require(sha.hexdigest()==expected.read_text().split()[0])
                print(name,nodes,'nodes.',accepted)

if __name__=='__main__':main()
