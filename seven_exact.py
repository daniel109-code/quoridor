#!/usr/bin/env python3
"""Check exact durations for the five solved equal-stock 7x7 openings."""
from argparse import ArgumentParser
from pathlib import Path
import re
import subprocess as sp
from replay import parse, replay


def check_game(folder,k,t,verify,variation):
    paths=[]
    for bound in (t-2,t):
        name=f'7-7-{k}-{bound}.live.qb'
        path=folder/name
        if not path.is_file() and not Path(str(path)+'.zst').is_file():path=Path('proofs')/name
        paths.append(path)

    def transfer(path,proc):
        if path.is_file():
            with path.open('rb') as f:
                while data:=f.read(262144):
                    proc.stdin.write(data)
        else:
            with sp.Popen(['zstd','-qdc',str(path)+'.zst'],stdout=proc.stdin) as dec:
                if dec.wait():raise ValueError(f'Cannot decode {path}')

    def run(program,files):
        with sp.Popen([program],stdin=sp.PIPE,stdout=sp.PIPE) as proc:
            for path in files:transfer(path,proc)
            proc.stdin.close()
            result=proc.stdout.read().decode()
            if proc.wait():raise ValueError('rejected proof')
            return result
    for path,bound,sign in zip(paths,(t-2,t),('NO_WIN_WITHIN_BOUND','WIN')):
        receipt=run(verify,[path]).strip()
        if not re.fullmatch(fr'ACCEPT 7x7 stock={k} target=P2 plies={bound} {sign} records=[0-9]+',receipt):
            raise ValueError(receipt)
        print(receipt,flush=True)
    name=Path('lines',f'7-7-{k}.moves')
    line=name.read_text()
    if variation and line!=run(variation,paths):
        raise ValueError(f'Unexpected example line for {k} walls')
    w,h,stock,winner,moves=parse(line)
    if (w,h,stock,winner,len(moves))!=(7,7,k,2,t):raise ValueError(name)
    replay(w,h,stock,winner,moves)
    print(f'7x7 with {k} walls per player. P2 wins in {t} plies.',flush=True)


if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--verify',type=Path,default=Path('build/verify'))
    args.add_argument('--directory',type=Path,default=Path('certificates'))
    args.add_argument('--variation',type=Path,help='also regenerate every example line from its two proofs')
    opt=args.parse_args()
    for k,t in enumerate((12,16,22,30,42)):
        check_game(opt.directory,k,t,opt.verify.resolve(),opt.variation.resolve() if opt.variation else None)
