#!/usr/bin/env python3
"""Compare target spending limits in QP11 with independent reachable game graphs."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import gc
import subprocess as sp
from replay import parse, replay
from validate import solve


def run(cmd, tape=None):
    child = sp.run(cmd, input=tape, capture_output=True)
    assert not child.returncode, (cmd, child.returncode, child.stderr[-400:])
    return child.stdout


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--bin', type=Path, default=Path('build'))
    parser.add_argument('--all-checkers', action='store_true')
    args = parser.parse_args()
    folder = args.bin
    verifiers = [folder / 'verify']
    if args.all_checkers:
        verifiers += [folder / 'verifyboth', folder / 'verifyslow']
    graphs = states = checked = replays = invalid = transfers = 0
    answers = {}
    for w,h,top in [(3,3,3), (2,4,2), (4,3,1), (3,4,1), (4,4,1)]:
        for stock in range(top+1):
            for target in (1,2):
                previous = None
                for lead in range(stock+1):
                    res = solve(w,h,stock,stock,lead_player=target,lead=lead)
                    state,plies = res[3][0],res[4][0]
                    states += len(res[0])
                    graphs += 1
                    del res
                    gc.collect()
                    winner = (1 if state == 1 else 2) if state else 0
                    bound = (plies+1)//2 if target==winner else 999
                    if previous is not None:
                        assert previous >= bound
                    previous = answers[w,h,stock,target,lead] = bound
                    d = bound if target==winner else h+3
                    pair = []
                    for depth in sorted({1,max(1,d-1),d,d+1}):
                        wins = depth >= bound
                        cmd = [folder/'replies','lead',*map(str,(w,h,stock,lead,target,depth)),
                               '--bits','11','--slots','8']
                        if wins:
                            cmd.append('--positive')
                        data = run(cmd)
                        header,body = data.split(b'\n',1)
                        assert header==f'QP11 {w} {h} {stock} {target} {depth} {lead}'.encode()
                        kind = 'WIN' if wins else 'NO_WIN_WITHIN_BOUND'
                        expected = (f'ACCEPT_LEAD {w}x{h} stock={stock} target=P{target} lead={lead} '
                                    f'plies={2*depth+target-2} {kind} records=').encode()
                        for program in verifiers:
                            assert run([program],data).startswith(expected)
                        checked += 1
                        if wins:
                            unrestricted = header.rsplit(b' ',1)[0].replace(b'QP11',b'QP6')+b'\n'+body
                            assert run([verifiers[0]],unrestricted).startswith(b'ACCEPT ')
                            transfers += 1
                        if depth in (bound-1,bound):
                            with TemporaryDirectory() as tmp:
                                idx = Path(tmp)/'index'
                                run([folder/'reduce','mark',idx],data)
                                live = run([folder/'reduce','copy',idx],data)
                                assert run([verifiers[0]],live).startswith(expected)
                                pair.append(live)
                        for limit in (-1,stock+1,100):
                            bad = header.rsplit(b' ',1)[0]+b' '+str(limit).encode()+b'\n'+body
                            for program in verifiers:
                                verdict = sp.run([program],input=bad,capture_output=True)
                                assert verdict.returncode and b'REJECT' in verdict.stderr
                                invalid += 1
                        if wins and lead and answers[w,h,stock,target,0] > depth:
                            bad = header.rsplit(b' ',1)[0]+b' 0\n'+body
                            for program in verifiers:
                                verdict = sp.run([program], input=bad, capture_output=True)
                                assert verdict.returncode and b'REJECT' in verdict.stderr
                                invalid += 1
                    if len(pair)==2:
                        text = run([folder/'variation'],b''.join(pair)).decode()
                        values = parse(text)
                        assert values[:4] == (w,h,(stock,stock,0,lead),target) and len(values[4])==plies
                        replay(*values)
                        replays += 1
    print(f'{graphs} games, {states} reachable positions, {checked} certificates, '
          f'{invalid} invalid proofs rejected by {len(verifiers)} checker builds.')
    print(f'{transfers} positive transfers checked with the unrestricted rules. {replays} optimal lines replayed.')


if __name__ == '__main__':
    main()
