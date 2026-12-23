#!/usr/bin/env python3
"""Compare 7x7 defenses with and without trying to preempt the opponent's wall."""
from argparse import ArgumentParser
from pathlib import Path
import tempfile
import subprocess as sp
import re
import hashlib
from branches import inventory


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--verify',type=Path)
    parser.add_argument('--full',action='store_true',help='also run the two searches without prevention')
    parser.add_argument('--save',type=Path,help='save the checked stream with move suggestions')
    opt=parser.parse_args()
    verify=opt.verify or opt.bin/'verify'
    branch=next(item for item in inventory if item.key=='7-7-10-36.d6h-d4v')
    for hints in (True,False):
        for enabled in ([True,False] if opt.full else [True]):
            cap=15700000 if hints else 1800000
            cmd=branch.command(opt.bin)
            cmd[cmd.index('--preempt')+1]='3' if enabled else '0'
            if not hints:
                i=cmd.index('--hints')
                del cmd[i:i+2]
            j=cmd.index('--line')
            cmd[j:j]=['--stats','--display','0','--limit',str(cap)]
            label=f'Suggestions {int(hints)} prevention {int(enabled)}'
            with tempfile.TemporaryFile() as output:
                result=sp.run(cmd,stdout=output,stderr=sp.PIPE)
                log=result.stderr.decode()
                match=re.search(r'^plies=32 .*?nodes=(\d+)',log,re.M)
                nodes=int(match[1]) if match else cap
                output.seek(0)
                check=sp.run([verify],stdin=output,capture_output=True)
                accepted=check.stdout.decode().strip()
                if check.returncode:
                    if enabled or 'UNKNOWN' not in log or b'REJECT' not in check.stderr:
                        raise AssertionError((label,log[-600:],check.stderr))
                    print(label,'visits',nodes,'unresolved. No accepted proof.',flush=True)
                    continue
                if result.returncode or not re.fullmatch(branch.expected(),accepted):
                    raise AssertionError((label,log[-600:],accepted))
                if enabled and hints:
                    output.seek(0)
                    raw=output.read()
                    if hashlib.sha256(raw).hexdigest()!=branch.digest():
                        raise AssertionError('Regeneration mismatch')
                    if opt.save:opt.save.write_bytes(raw)
                print(label,'visits',nodes,accepted,flush=True)


if __name__=='__main__':main()
