#!/usr/bin/env python3
"""Regenerate and check the exact response-limited 9 by 9 games."""
from argparse import ArgumentParser
import csv
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory
from replay import parse, replay


@dataclass(frozen=True)
class Case:
    rule: str
    walls: int
    extra: int
    winner: int
    length: int

    @property
    def mode(self):
        return {'saved': 1, 'immediate': 2}[self.rule]

    @property
    def key(self):
        return f'{self.mode}-{self.walls}-{self.extra}'

    def command(self, folder, high):
        return [folder/'replies', self.rule, '9', '9', str(self.walls), str(self.extra),
                str(self.winner), str((self.length+1)//2-1+high),
                '--bits', '17', '--slots', '16'] + (['--positive'] if high else [])

    def check(self, folder, data, high):
        out = sp.check_output([folder/'verify'], input=data, text=False).decode().strip()
        length = self.length - 2 + 2*high
        tag = 'WIN' if high else 'NO_WIN_WITHIN_BOUND'
        expected = (f'ACCEPT_REPLIES 9x9 mode={self.mode} target=P{self.winner} walls={self.walls} '
                    f'allowance={self.extra} plies={length} {tag} records=')
        if not out.startswith(expected):
            raise ValueError(f'Unexpected claim {out}')
        print(out, flush=True)
        return int(out[len(expected):])

    def rerun(self, folder, high):
        with TemporaryDirectory() as tmp:
            idx = Path(tmp)/'index'
            raw = Path(tmp)/'raw.qb'
            with raw.open('wb') as f:
                sp.run(self.command(folder, high), stdout=f, check=True)
            with raw.open('rb') as f:
                sp.run([folder/'verify'], stdin=f, check=True, stdout=sp.DEVNULL)
            with raw.open('rb') as f:
                sp.run([folder/'reduce', 'mark', idx], stdin=f, check=True)
            with raw.open('rb') as f:
                return sp.check_output([folder/'reduce', 'copy', idx], stdin=f)

    def verify(self, folder, rerun, save):
        tapes, row = [], []
        for high, label in enumerate(('lower','upper')):
            path = Path('certificates',f'responses-{self.key}-{label}.qb.zst')
            if rerun or save:
                data = self.rerun(folder, high)
            else:
                data = sp.check_output(['zstd','-qdc',path])
            count = self.check(folder, data, high)
            if save:
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(sp.check_output(['zstd','-3','-qc'], input=data))
            elif rerun and data != sp.check_output(['zstd','-qdc',path]):
                raise ValueError(f'Regenerated certificate differs from {path}')
            row += [str(path), count, sha256(data).hexdigest()]
            tapes.append(data)
        line = sp.check_output([folder/'variation'], input=b''.join(tapes)).decode()
        values = parse(line)
        if values[:4] != (9,9,(self.walls,self.extra,self.mode),self.winner) or len(values[4]) != self.length:
            raise ValueError(f'Bad line for {self}')
        replay(*values)
        path = Path('reply-lines',self.key+'.moves')
        if save:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(line)
        elif path.read_text()!=line:
            raise ValueError(f'Regenerated line differs from {path}')
        return [self.rule,self.walls,self.extra,f'P{self.winner}',self.length,str(path),*row]


cases = [
    Case('saved', 1, 0, 2, 20),
    Case('saved', 2, 0, 2, 26),
    Case('saved', 3, 0, 1, 33),
    Case('saved', 2, 1, 2, 26),
    Case('saved', 3, 1, 2, 36),
    Case('immediate', 1, 0, 2, 20),
    Case('immediate', 2, 0, 1, 23),
    Case('immediate', 2, 1, 2, 26),
    Case('immediate', 3, 1, 2, 38),
]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--bin', type=Path, default=Path('build'))
    parser.add_argument('--rerun', action='store_true',help='also regenerate and byte-compare the proof graphs')
    parser.add_argument('--save', action='store_true',help='regenerate and replace the saved proofs and lines')
    parser.add_argument('--csv',type=Path)
    parser.add_argument('keys', nargs='*', choices=None)
    args = parser.parse_args()
    unknown = set(args.keys)-{case.key for case in cases}
    if unknown:
        parser.error(f'Unknown response games {unknown}')
    rows=[]
    for case in cases:
        if not args.keys or case.key in args.keys:
            rows.append(case.verify(args.bin,args.rerun,args.save))
    if args.csv:
        with args.csv.open('w') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(['response_rule','P1_stock','P2_extra','winner','exact_plies','line',
                             'lower_proof','lower_records','lower_sha256','upper_proof','upper_records','upper_sha256'])
            writer.writerows(rows)
    print(f'{len(rows)} exact games checked under explicit reply rules.')


if __name__=='__main__':
    main()
