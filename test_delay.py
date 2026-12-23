"""Measure the spare wall and shared path certificates against fixed depths."""
import argparse
from pathlib import Path
import re
import resource
import subprocess as sp
import tempfile


def number(data, tag):
    m = re.search(rb'(?:^| )' + tag.encode() + rb'(\d+)', data, flags=re.MULTILINE)
    if not m:
        raise ValueError((tag, data[-1024:]))
    return int(m[1])


def cpu():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def measure(binary, target, d, occupied, bypass, spare, checker):
    cmd = [binary/'delay', '9', '9', '10', str(target), str(d), '--bits', '19',
           '--slots', '192', '--ahead', '7', '--covered', str(occupied),
           '--bypass', str(bypass), '--spare', str(spare)]
    with tempfile.TemporaryFile() as logs:
        elapsed = cpu()
        with sp.Popen(cmd, stdout=sp.PIPE, stderr=logs) as p:
            with p.stdout as stream:
                accepted = sp.run([binary/checker], stdin=stream, stdout=sp.PIPE, check=True)
            if p.wait():
                raise RuntimeError(cmd)
        elapsed = cpu() - elapsed
        logs.seek(0)
        data = logs.read()
    plies = 2*d - (target == 1)
    if not accepted.stdout.startswith(
            f'ACCEPT 9x9 stock=10 target=P{target} plies={plies} NO_WIN_WITHIN_BOUND '.encode()):
        raise RuntimeError(accepted.stdout)
    nodes = number(data, 'nodes=')
    claims = number(data, 'claims ')
    counts = [number(data, tag) for tag in ('occupied ', 'bypass ', 'used ')]
    if not (claims == number(accepted.stdout, 'records=') and
            all(enabled or count == 0 for enabled,count in zip((occupied,bypass,spare),counts))):
        raise RuntimeError((data, accepted.stdout))
    print(f'P{target} {plies:2d}  {occupied} {bypass} {spare}   {nodes:10d} {claims:10d}  '
          f'{counts[0]:10d} {counts[1]:10d} {counts[2]:8d}   {elapsed:8.3f}   ACCEPT', flush=True)
    return nodes,claims,counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bin', type=Path, default=Path('build'))
    parser.add_argument('--checker', default='verify')
    parser.add_argument('--large', action='store_true')
    parser.add_argument('--through40', action='store_true')
    args = parser.parse_args()
    print('Commands use delay 9 9 10 target turns --bits 19 --slots 192 --ahead 7')
    print('Options C, B, S are --covered, --bypass, --spare. Total CPU time includes the checker.')
    print('P ply  C B S        nodes     claims    occupied     bypass    spare        CPU    result')
    cases = [(1,16), (2,18)]
    if args.large:
        cases += [(1,18),(2,19)]
    if args.through40:
        cases += [(2,20)]
    for target, turns in cases:
        for c,b,s in [(0,0,0),(1,0,0),(1,1,0),(1,1,1)]:
            if turns == 20 and (c,b,s) in ((1,0,0),(1,1,1)):
                continue
            measure(args.bin,target,turns,c,b,s,args.checker)


if __name__ == '__main__':
    main()
