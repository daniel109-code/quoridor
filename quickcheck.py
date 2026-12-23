#!/usr/bin/env python3
"""Check all 32 lower and upper proofs, including expected target, sign and horizon."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess as sp

from queries import inventory, pipe


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--verify', type=Path, default=Path('build/verify'))
    parser.add_argument('--directory', type=Path, default=Path('certificates'))
    args = parser.parse_args()
    accepted = []
    for q in inventory():
        if q.stock > 3:
            continue
        file = args.directory / (q.key + '.live.qb')
        command = [str(args.verify.resolve())]
        if file.is_file():
            with file.open('rb') as f:
                out = sp.check_output(command, stdin=f).decode('ascii')
        else:
            out = pipe(['zstd','-qdc',str(file)+'.zst'], command, capture=True)
        q.check(out)
        accepted.append(q)
    if len(accepted) != 32:
        raise ValueError('incomplete proof set')
    for neg, pos in zip(accepted[::2], accepted[1::2]):
        if not (neg.size == pos.size and neg.stock == pos.stock and neg.player == pos.player
                and not neg.win and pos.win and neg.plies+2 == pos.plies):
            raise ValueError('incorrectly paired horizons')
        print(f'{pos.size}x{pos.size} with {pos.stock} walls each, P{pos.player} in {pos.plies} plies')
    print('All 16 exact results checked.')


if __name__ == '__main__':
    main()
