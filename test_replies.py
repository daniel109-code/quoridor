#!/usr/bin/env python3
"""Check QP10 using independent retrograde games and a second rules implementation."""
from argparse import ArgumentParser
import gc
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory
from validate import solve
from replay import parse, replay


def call(args, data=None):
    trial = sp.run(args, input=data, capture_output=True)
    assert trial.returncode == 0, (args, trial.returncode, trial.stderr[-500:])
    return trial.stdout


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--bin', type=Path, default=Path('build'))
    parser.add_argument('--all-checkers', action='store_true')
    args = parser.parse_args()
    folder = args.bin
    verifiers = [folder / 'verify']
    if args.all_checkers:
        verifiers += [folder / 'verifyboth', folder / 'verifyslow']
    total = states = checked = invalid = 0
    cases = {3: [(0, 0), (1, 0), (2, 0), (3, 0), (0, 2), (1, 1), (2, 1), (2, 2)],
             4: [(0, 1), (1, 0)]}
    for size, limits in cases.items():
        for m, r in limits:
            for mode, name in [(1, 'saved'), (2, 'immediate')]:
                graph = solve(size, size, m, r, replies=mode)
                states += len(graph[0])
                total += 1
                status, plies = graph[3][0], graph[4][0]
                del graph
                gc.collect()
                assert status in (-1, 0, 1)
                winner = (1 if status == 1 else 2) if status else 0
                for target in (1, 2):
                    d = (plies + 1) // 2 if target == winner else size + 3
                    tapes = []
                    for depth in sorted({1, max(d - 1, 1), d, d + 2}):
                        wins = target == winner and depth >= d
                        params = [folder/'replies', name, *map(str, (size, size, m, r, target, depth)),
                                  '--bits', '11', '--slots', '8']
                        if wins:
                            params.append('--positive')
                        data = call(params)
                        header, body = data.split(b'\n', 1)
                        fields = header.split()
                        assert fields[0] == b'QP10'
                        assert list(map(int, fields[1:])) == [size, size, m+r if mode == 1 else max(m, 2*r+1), target, depth, mode, m, r]
                        expected = (f'ACCEPT_REPLIES {size}x{size} mode={mode} target=P{target} '
                                    f'walls={m} allowance={r} plies={2*depth+target-2} '
                                    + ('WIN' if wins else 'NO_WIN_WITHIN_BOUND') + ' records=')
                        checked += 1
                        for program in verifiers:
                            assert call([program], data).startswith(expected.encode())
                        if target == winner and depth in (d-1, d):
                            with TemporaryDirectory() as tmp:
                                idx = Path(tmp)/'index'
                                call([folder/'reduce', 'mark', idx], data)
                                live = call([folder/'reduce', 'copy', idx], data)
                                assert call([verifiers[0]], live).startswith(expected.encode())
                                tapes.append(live)
                        for index, value in ((6, 0), (6, 3), (7, -1), (7, 11), (8, -1), (8, 11), (3, 25)):
                            bad = fields.copy()
                            bad[index] = str(value).encode()
                            forged = b' '.join(bad) + b'\n' + body
                            for program in verifiers:
                                verdict = sp.run([program], input=forged, capture_output=True)
                                assert verdict.returncode and b'REJECT' in verdict.stderr, (program, bad)
                                invalid += 1
                    if len(tapes) == 2:
                        line = call([folder/'variation'], b''.join(tapes)).decode()
                        values = parse(line)
                        assert values[:4] == (size, size, (m, r, mode), winner) and len(values[4]) == plies
                        replay(*values)
    bank = Path('certificates/reply3.bank').read_bytes()
    checked_bank = call([folder / 'checkinitiative'], bank)
    assert b'wins by ply 33' in checked_bank and b'57917' in checked_bank
    for bad in (bank.replace(b'BANK1 3 0 17', b'BANK1 3 0 16'),
                bank.replace(b'BANK1 3 0 17', b'BANK1 2 0 17'),
                bank.replace(b'BANK1 3 0 17', b'BANK1 3 1 17'),
                bank.replace(b'BANK1', b'BANK2')):
        rejected = sp.run([folder/'checkinitiative'], input=bad, capture_output=True)
        assert rejected.returncode and b'REJECT' in rejected.stderr
    print(f'{total} games, {states} reachable positions, {checked} certificates, '
          f'{invalid} invalid headers rejected by {len(verifiers)} checker builds.')
    print(checked_bank.decode(), end='')


if __name__ == '__main__':
    main()
