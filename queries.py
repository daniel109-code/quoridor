#!/usr/bin/env python3
"""Regenerate proof streams for selected initial positions. Only a checker acceptance counts."""
from argparse import ArgumentParser
from dataclasses import dataclass
import csv
from pathlib import Path
import subprocess as sp
import tempfile
import sys


@dataclass(frozen=True)
class Claim:
    size: int
    stock: int
    player: int
    plies: int
    win: bool

    @property
    def key(self):
        return f'{self.size}-{self.size}-{self.stock}-{self.plies}'

    def command(self, folder):
        n = self.size
        d = (self.plies + 1) // 2
        if d * 2 + self.player - 2 != self.plies:
            raise ValueError(f'wrong ply parity for {self.key}')
        base = [str(x) for x in (n, n, self.stock, self.player, d, d)]
        method = dict(frontier_methods()).get(self)
        if method == 'full':
            engine = 'streamwide'
            options = ('--bits 18 --slots 16 --trim --sibling --local --forward-hints --bulk 1 '
                       '--shift --colors 7 --rebut 15 --trim-steps --trim-routes --bounce 3 '
                       '--exclude --order --delay --bridge 7').split()
        elif method == 'reuse':
            engine = 'stream'
            options = ('--bits 19 --slots 384 --trim --narrow 9 --sibling --miss 18 --bulk 1 '
                       '--exclude --bridge 7 --ahead 7 --plan 1 --mix 40 --quick 3 '
                       '--reuse-wall 7 --relay 15').split()
        elif method and method.startswith('high'):
            engine = 'stream'
            ahead, rank, quick = map(int,method[4:].split('-'))
            options = (f'--bits 19 --slots 384 --trim --narrow {rank} --sibling --miss 18 --bulk 1 '
                       f'--exclude --bridge 7 --ahead {ahead} --threshold {ahead+1} --plan 1 '
                       f'--mix 40 --quick {quick} --reuse-wall 7 --relay 15').split()
        elif method in ('side','setup','joint','preempt','fold','race','sprint','quickfold','early','chain','sustain','timed'):
            engine = 'stream'
            options = ('--bits 20 --slots 384 --trim --narrow 16 --sibling --miss 19 --bulk 1 '
                       '--exclude --bridge 7 --plan 1 --mix 40 --reuse-wall 7 --relay 15 '
                       '--colors 7 --refuge 15 --all-prior 15 --ahead 8 --threshold 9 '
                       '--quick 7').split()
            if method in ('setup','joint','preempt','fold','race','sprint','quickfold','early','chain','sustain','timed'):
                options += ['--setup', '2', '--setup-last', '8' if method!='setup' else '6']
            if method in ('side','joint','preempt','fold','race','sprint','quickfold','early','chain','sustain','timed'):
                options += ['--pivot-last', '9']
            if method in ('preempt','fold','race','sprint','quickfold','early','chain','sustain','timed'):options += ['--preempt','3']
            if method in ('sprint','race','quickfold','early','chain','sustain','timed'):
                options[1]='19'
                options[3]='176'
                options[options.index('--miss')+1]='18'
                options+=['--sprint','1' if method=='race' else '4']
            if method in ('early','chain'):options+=['--slack','1']
            if method=='timed':
                options+=['--slack','2','--pace','150','--pool','15','--batch','--prefer','e1h','--limit','88000000']
            if method=='sustain':
                options+=['--slack','3','--pace','1200','--pool','15','--batch','--prefer','d1v','--limit','72000000']
            if method=='chain':
                options+=['--batch','--prefer','f1h','--limit','68000000']
            if method=='quickfold':
                options+=['--include-proof','-','--batch','--prefer','d2h','--postpone','c2v','--fold','--limit','86000000']
            if method=='race':
                options+=['--batch','--limit','108000000']
                if self.player==1:options+=['--include-proof','-','--prefer','b2v','--postpone','d2','--fold']
                else:options+=['--prefer','d5h']
            if method=='fold':
                options += ['--include-proof','-','--batch','--prefer','d2h','--postpone','d2','--fold','--limit','135000000']
            options += ['--hints', str(Path('hints') / (self.key+'.hints'))]
        elif method == 'extend':
            engine = 'stream'
            options = ('--bits 20 --slots 512 --trim --narrow 14 --sibling --miss 19 --bulk 1 '
                       '--exclude --bridge 7 --ahead 7 --threshold 8 --plan 1 --mix 40 --quick 7 '
                       '--reuse-wall 7 --relay 15').split()
            options += ['--hints', str(Path('hints') / (self.key+'.hints'))]
        elif method == 'lookahead':
            engine = 'stream'
            options = ('--bits 20 --slots 512 --trim --narrow 8 --sibling --bulk 1 '
                       '--exclude --bridge 7 --miss 19 --ahead 7').split()
        elif method in ('guided','flipped','compact','cyclic'):
            engine = 'streamwide'
            options = ('--bits 22 --slots 64 --order --forward-hints --local --shift '
                       '--sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3').split()
            if method in ('flipped','compact','cyclic'):
                options[1], options[3] = '21', '48'
            options += ['--hints', str(Path('hints') / (self.key+'.hints'))]
            if self.key not in ('7-7-5-48','9-9-5-50'):
                options += ['--colors','7','--rebut','15']
            if method in ('flipped','compact','cyclic') and self.key != '9-9-5-39':
                options += ['--refuge','15','--fuse','3']
            if method=='cyclic':
                engine='cyclic'
                options += ['--loop','--escape','25000','--defer-mib','256']
        elif method == 'walls':
            options = ['--bits','18','--slots','256','--trim','--narrow','6','--sibling',
                       '--bulk','1','--exclude','--bridge','7','--miss','16','--ahead','6']
            engine = 'stream'
        elif method is not None:
            raise ValueError(f'unknown search method {method} for {self.key}')
        elif self.key == '6-6-5-41' and self.win:
            engine = 'streamwide'
            base[-2:]=['20','20']
            options = ('--bits 22 --slots 64 --order --forward-hints --local --shift '
                       '--sibling --trim --exclude --bulk 1 --trim-steps --trim-routes '
                       '--bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --positive '
                       '--loop --escape 25000 --batch --prefer d5 --limit 1800000000 '
                       '--hints hints/6-6-5-41.center.hints').split()
        elif self.key == '9-9-10-44':
            engine = 'stream'
            options = ('--batch --prefer b7v --bits 21 --slots 1024 --trim --narrow 14 '
                       '--sibling --bulk 1 --exclude --bridge 7 --limit 900000000 '
                       '--miss 20 --ahead 7 --plan 1 --mix 40 --quick 3 '
                       '--hints hints/9-9-10-44.hints').split()
        elif self.key == '9-9-10-41':
            engine = 'stream'
            options = ('--batch --postpone d2v --bits 21 --slots 1024 --trim --narrow 12 '
                       '--sibling --bulk 1 --exclude --bridge 7 --limit 900000000 '
                       '--miss 20 --ahead 7 --plan 1 --mix 40 --quick 3 '
                       '--hints hints/9-9-10-41.hints').split()
        elif self.stock == 10:
            options = ['--bits','22','--slots','1024','--trim','--narrow','6','--sibling',
                       '--bulk','1','--exclude','--bridge','7']
            engine = 'stream'
        else:
            engine = 'streamwide'
            if self.stock <= 3:
                bits, slots = 19, 32
            elif n <= 7 or (n == 9 and self.stock == 4 and self.plies in (44,46)):
                bits, slots = 22, 64
            else:
                bits, slots = 23, 96
            options = ['--bits',str(bits),'--slots',str(slots),'--order','--forward-hints',
                       '--local','--shift','--sibling','--trim','--exclude','--bulk','1',
                       '--trim-steps','--trim-routes']
            book = Path('hints') / (self.key + '.hints')
            if book.is_file():
                options += ['--hints', str(book)]
            if n == 9 and self.stock == 4 and self.plies in (44,46):
                options += ['--bounce', '3']
            if self.win:
                options += ['--positive','--loop','--escape','25000']
        return [str(folder / engine), *base, *options, '--proof','-']

    def pipeline(self,folder):
        cmd=self.command(folder)
        if self.key=='7-7-10-33' and dict(frontier_methods()).get(self) in ('fold','race','quickfold'):
            return [['zstd','-qdc','certificates/7-7-10-33.d2.live.qb.zst'],cmd]
        if (self.key=='7-7-10-36' and dict(frontier_methods()).get(self)=='race') or dict(frontier_methods()).get(self) in ('chain','sustain','timed'):
            return [cmd+['--line','d6h'],[sys.executable,'promote.py','d6h']]
        if self.key=='6-6-5-41' and self.win:
            return [cmd+['--line','d2'],[sys.executable,'promote.py','d2']]
        if self.key=='9-9-10-44':
            return [cmd+['--line','d8h'],[sys.executable,'promote.py','d8h']]
        return [cmd]

    def expected(self):
        kind = 'WIN' if self.win else 'NO_WIN_WITHIN_BOUND'
        return f'ACCEPT {self.size}x{self.size} stock={self.stock} target=P{self.player} plies={self.plies} {kind} records='

    def check(self, result):
        print(result.strip(), flush=True)
        if not result.startswith(self.expected()):
            raise ValueError(f'unexpected result for {self.key}')

    def run(self, folder, save):
        if save is None:
            checked = pipe(*self.pipeline(folder), [str(folder/'verify')], capture=True)
            self.check(checked)
            return
        save.mkdir(exist_ok=True, parents=True)
        out = save / (self.key + '.live.qb.zst')
        if out.exists():
            raise FileExistsError(out)
        with tempfile.TemporaryDirectory(dir=save) as temp:
            path = Path(temp)
            idx = str(path / 'index')
            raw = str(path / 'raw.zst')
            live = path / 'live.zst'
            pipe(*self.pipeline(folder), ['zstd','-q','-1','-o',raw])
            pipe(['zstd','-qdc',raw], [str(folder/'reduce'),'mark',idx])
            pipe(['zstd','-qdc',raw], [str(folder/'reduce'),'copy',idx], ['zstd','-q','-5','-o',str(live)])
            checked = pipe(['zstd','-qdc',str(live)], [str(folder/'verify')], capture=True)
            self.check(checked)
            live.rename(out)


def pipe(*commands, capture=False):
    """Run a pipeline with proper error propagation and no shell interpolation."""
    procs = []
    data = None
    try:
        for i, cmd in enumerate(commands):
            need_output = capture or i + 1 < len(commands)
            proc = sp.Popen(cmd, stdin=data, stdout=sp.PIPE if need_output else None)
            procs.append(proc)
            if data is not None:
                data.close()
            data = proc.stdout
        out = procs[-1].communicate()[0]
        for proc in reversed(procs):
            if proc.wait():
                raise sp.CalledProcessError(proc.returncode, proc.args)
        if capture:
            return out.decode('ascii')
    finally:
        if data is not None:
            data.close()
        for proc in reversed(procs):
            if proc.poll() is None:
                proc.terminate()
            proc.wait()


def exact(n, k, p, plies):
    return [Claim(n, k, p, t, t == plies) for t in (plies-2, plies)]


def frontier_methods():
    path = Path(__file__).with_name('frontier.csv')
    if path.is_file():
        with path.open() as f:
            for row in csv.DictReader(f):
                for p in (1, 2):
                    if val := row['P'+str(p)]:
                        claim = Claim(int(row['size']), int(row['stock']), p, int(val), False)
                        yield claim, row.get(f'P{p}_method','walls')


def frontier():
    for q, _ in frontier_methods():
        yield q


def inventory():
    rows = {
        6: (9, 11, 17, 27, 31),
        7: (12, 16, 22, 30, 42),
        8: (13, 15, 21, 35, 45),
        9: (16, 20, 26, 36, 46)
    }
    for n, entries in rows.items():
        for k, plies in enumerate(entries):
            yield from exact(n, k, 1 + n % 2, plies)
    yield Claim(6, 5, 1, 41, True)
    yield Claim(9, 4, 2, 56, True)
    for t in (31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 44):
        yield Claim(9, 10, 2 - t % 2, t, False)
    yield from frontier()


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('key', nargs='*', help='one or more keys listed by --list')
    parser.add_argument('--small', action='store_true', help='all square queries with at most three walls each')
    parser.add_argument('--list', action='store_true', help='print known queries without running them')
    parser.add_argument('--folder', default=Path('build'), type=Path, help='directory containing the executables')
    parser.add_argument('--save', type=Path, help='save checked, reduced proofs here, using reduce and zstd')
    args = parser.parse_args()
    known = {q.key:q for q in inventory()}
    if args.list:
        for q in known.values():
            print(q.key, 'P'+str(q.player), 'WIN' if q.win else 'NO_WIN_WITHIN_BOUND')
    else:
        if not args.key and not args.small:
            parser.error('specify --list, --small or a query')
        keys = list(args.key)
        if args.small:
            keys += [q.key for q in known.values() if q.stock <= 3]
        for name in dict.fromkeys(keys):
            if name not in known:
                parser.error('unknown query '+name)
            known[name].run(args.folder, args.save)
