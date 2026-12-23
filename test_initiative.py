#!/usr/bin/env python3
"""Regenerate and tamper with the restricted-strategy certificates."""
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory
import sys


def main():
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else Path('build')
    verify=folder/'checkinitiative'
    build=folder/'initiative'
    for k,params in [(2,['2','0','12']),(3,['3','0','14','0','d2v'])]:
        proof=Path(f'certificates/reply{k}.init').read_bytes()
        with TemporaryDirectory() as temp:
            path=Path(temp)/'small.init'
            raw=sp.check_output([build,*params])
            sp.run([verify,path],input=raw,check=True)
            assert proof==path.read_bytes()
        sp.run([verify],input=proof,check=True,stdout=sp.DEVNULL)
    good=Path('certificates/reply2.init').read_bytes()
    lines=good.splitlines(keepends=True)
    bad=[
        good.replace(b'INIT1',b'INIT2'),
        good.replace(b'INIT1 2 0 12',b'INIT1 2 1 12'),
        good.replace(b'INIT1 2 0 12',b'INIT1 1 0 12'),
        good.replace(b'INIT1 2 0 12',b'INIT1 2 0 11'),
        good.replace(b' 141\n',b' 150\n'),
        good.replace(b' 141\n',b' 256\n'),
        good.replace(b' 141\n',b' 255\n'),
        good.replace(b' 7 28\n',b' 7 36\n'),
        good+lines[1],good+b' 21',b''.join(lines[:4]+lines[5:]),
        b''.join(lines[:-3]),
    ]
    for n,trial in enumerate(bad):
        result=sp.run([verify],input=trial,capture_output=True)
        assert result.returncode==1 and result.stderr.startswith(b'REJECT'),(n,result)
    print('Both policies regenerated.',len(bad),'altered policies rejected.')


if __name__=='__main__':
    main()
