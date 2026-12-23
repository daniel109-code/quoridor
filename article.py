#!/usr/bin/env python3
"""Compare the complete table with the reference and the two independent solvers."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import subprocess as sp
import sys


def reference():
    for line in Path('slatton.txt').read_text().splitlines()[1:]:
        if line.strip():
            w, x, h, *out = line.split()
            assert x == 'x' and len(out) == 11
            for k, outcome in enumerate(out):
                yield (int(w),int(h),k), {'1':'P1','2':'P2','?':None,'D':'D'}[outcome]


def read(path, case):
    w,h,k = case
    header,*moves = path.read_text().splitlines()
    if header != f'width={w} height={h} walls={k}':
        raise ValueError(f'wrong board in {path}')
    return parse_moves(moves,case,path.suffix=='.txt',path)


def parse_moves(moves,case,exact,path):
    w,h,k = case
    scores = {}
    for move in moves:
        name, result, *duration = move.split()
        if result not in ('P1','P2','D') or len(duration)!=int(exact) or name in scores:
            raise ValueError(f'bad entry {move} in {path}')
        t = int(duration[0]) if exact else None
        if exact and not ((t==-1 and result=='D') or
                          (t>0 and result == ('P1' if t%2 else 'P2'))):
            raise ValueError(f'bad duration {move} in {path}')
        scores[name] = result, t
    # In the empty opening, either side can reach the goal after any single
    # wall for W > 2. On two files all horizontal walls cut the entire board.
    expected = {'root', chr(97+w//2)+'2'} | {
        chr(97+col)+'1' for col in (w//2-1,w//2+1) if 0<=col<w}
    if k:
        expected |= {chr(97+i)+str(j+1)+orientation for i in range(w-1)
                     for j in range(h-1) for orientation in ('hv' if w>2 else 'v')}
    if set(scores)!=expected:
        raise ValueError(f'missing or extra moves {expected ^ set(scores)} in {path}')
    best = max((v for a,v in scores.items() if a!='root'),
               key=lambda v:({'P1':1,'D':0,'P2':-1}[v[0]], (v[1] or 0)*(-1 if v[0]=='P1' else 1)))
    if scores['root'] != best:
        raise ValueError(f'inconsistent root {path}')
    return scores


def values(scores):
    return {k:v[0] for k,v in scores.items()}


def generate(args, case, engine, path):
    key = path.stem
    timing = path.with_suffix('.log' if engine=='exact' else '.wlog')
    print(f'Running {engine} on {key}', flush=True)
    tmp = path.with_name('.'+path.name)
    with tmp.open('w') as f, timing.open('w') as log:
        sp.run([str(args.bin/engine), *map(str,case), str(args.threads)],
               stdout=f, stderr=log,check=True)
    read(tmp,case)
    tmp.rename(path)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--results',type=Path,default=Path('results'))
    parser.add_argument('--run',choices=('exact','threshold','both'))
    parser.add_argument('--threads',type=int,default=1)
    parser.add_argument('--blanks',action='store_true',help='only the six reference question marks')
    parser.add_argument('--require-both',action='store_true')
    parser.add_argument('--openings',type=Path,help='write every opening checked in both programs to a CSV')
    parser.add_argument('--max-anchors',type=int,default=31)
    parser.add_argument('--max-stock',type=int,default=10)
    parser.add_argument('--overwrite',action='store_true')
    args=parser.parse_args()
    args.results.mkdir(parents=True,exist_ok=True)
    count=both=blanks=agree=0
    openings=[]
    cases=list(reference())
    cases.sort(key=lambda t:((t[0][0]-1)*(t[0][1]-1),t[0][2],t[0][0]))
    for case,expected in cases:
        w,h,k = case
        if args.blanks and expected is not None:continue
        if (w-1)*(h-1)>args.max_anchors or k>args.max_stock:continue
        key = '-'.join(map(str,case))
        found=[]
        for engine,ext in [('threshold','wdl'),('exact','txt')]:
            path = args.results / (key+'.'+ext)
            if args.run in (engine,'both') and (args.overwrite or not path.is_file()):
                generate(args,case,engine,path)
            if path.is_file():
                found.append(read(path,case))
        if not found or (args.require_both and len(found)!=2):
            sys.exit('Incomplete results for '+key)
        if len(found)==2:
            if values(found[0])!=values(found[1]):
                sys.exit('Opening outcomes disagree at '+key)
            both+=1
            for move,(outcome,distance) in found[-1].items():
                if move!='root':
                    openings.append((*case,move,outcome,distance if distance>0 else '',
                                     int((outcome,distance)==found[-1]['root'])))
        winner,t = found[-1]['root']
        if expected is not None and winner != expected:
            sys.exit(f'{key} reports {winner}, reference says {expected}')
        if expected is None:
            blanks+=1
            print(f'Filled {key} {winner} in {t or "?"} plies')
        else:
            agree+=1
        count+=1
    print(f'{count} table entries checked, {agree} match existing outcomes, {blanks} filled.')
    print(f'Both solvers agree on every first move in {both} entries.')
    if args.openings:
        with args.openings.open('w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(('width','height','walls_each','opening','winner','exact_plies','optimal'))
            writer.writerows(openings)
        print(f'Wrote {len(openings)} opening outcomes to {args.openings}.')


if __name__ == '__main__':
    main()
