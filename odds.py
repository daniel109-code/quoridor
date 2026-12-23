#!/usr/bin/env python3
"""Check starting positions with unequal inventories without using equal-stock results."""
import argparse
import csv
from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import subprocess as sp
from replay import parse, replay


@dataclass(frozen=True)
class Game:
    n: int
    first: int
    second: int
    winner: int
    bound: int
    exact: bool = True
    lower: int = 0

    @property
    def name(self):
        return f'{self.n}-{self.first}-{self.second}'

    def queries(self):
        if self.exact:
            yield Query(self,self.bound-2,False)
        elif self.lower:
            yield Query(self,self.lower,False)
        yield Query(self,self.bound,True)


@dataclass(frozen=True)
class Query:
    game: Game
    plies: int
    positive: bool

    def parameters(self):
        g=self.game
        a,b=(g.first,g.second) if g.winner==1 else (g.second,g.first)
        d=(self.plies+1)//2
        if d<1 or 2*d-(g.winner==1)!=self.plies or a==b:
            raise ValueError(f'bad horizon or stock for {g.name}')
        return g.n,g.winner,a,b,d

    def key(self):
        return 'odd-'+'-'.join(map(str,self.parameters()))

    def command(self,folder):
        n,p,a,b,d=self.parameters()
        cmd=[folder/'streamwide', *map(str,(n,n,max(a,b),p,d,d)),
             '--target-stock',str(a),'--opponent-stock',str(b)]
        cmd+=('--bits 19 --slots 32' if b<5 else '--bits 20 --slots 40').split()
        cmd+=('--order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 '
              '--trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3').split()
        if self.positive:
            cmd+=['--positive','--loop','--escape','25000']
        hints=Path('hints',self.key()+'.hints')
        if hints.is_file():
            cmd+=['--hints',hints]
        return cmd+['--proof','-']

    def row(self):
        g=self.game
        receipt=Path('results',f'verify-{self.key()}.log')
        label='WIN' if self.positive else 'NO_WIN_WITHIN_BOUND'
        pattern=fr'ACCEPT_ODDS {g.n}x{g.n} stocks={g.first},{g.second} target=P{g.winner} plies={self.plies} {label} records=(\d+)'
        match=re.fullmatch(pattern,receipt.read_text().strip())
        digest=Path('results',f'proof-{self.key()}.raw.sha256').read_text().split()[0]
        if not match or not re.fullmatch('[a-f0-9]{64}',digest):
            raise ValueError(f'missing receipt or hash for {self.key()}')
        return [g.name,g.n,g.first,g.second,f'P{g.winner}',g.bound if g.exact else '',
                self.key(),self.plies,'win by' if self.positive else 'cannot force by',match[1],str(receipt),digest]

    def run(self,folder,output=None):
        row=self.row()
        digest=hashlib.sha256()
        with sp.Popen(self.command(folder),stdout=sp.PIPE) as solver:
            with sp.Popen([folder/'verify'],stdin=sp.PIPE,stdout=sp.PIPE) as check:
                for block in iter(lambda:solver.stdout.read(1<<18),b''):
                    check.stdin.write(block)
                    digest.update(block)
                    if output:
                        output.write(block)
                check.stdin.close()
                verdict=check.stdout.read().decode().strip()
                if check.wait()!=0 or solver.wait()!=0 or verdict!=Path(row[-2]).read_text().strip():
                    raise RuntimeError(f'verification failed for {self.key()}')
        if digest.hexdigest()!=row[-1]:
            raise RuntimeError(f'changed stream for {self.key()}')
        print(verdict,flush=True)


def inventory():
    return [
        Game(6,0,1,1,11), Game(6,1,2,2,16), Game(6,2,3,2,24), Game(6,3,4,2,30),
        Game(7,1,0,1,13), Game(7,2,1,1,17), Game(7,3,2,1,21), Game(7,4,3,1,29),
        Game(7,5,4,1,65,False),
        Game(8,0,1,1,15), Game(8,1,2,1,21), Game(8,2,3,2,26), Game(8,3,4,2,34),
        Game(9,1,0,1,17), Game(9,2,1,1,21), Game(9,3,2,1,25),
        Game(9,4,3,1,35), Game(9,5,4,1,47,False), Game(9,6,5,1,69,False),
    ]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=Path('build'))
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--lines',type=Path,help='generate and replay optimal lines for exact cases')
    parser.add_argument('--all',action='store_true',help='recheck the complete inventory')
    parser.add_argument('games',nargs='*',help='side-P1stock-P2stock, for example 9-2-1')
    args=parser.parse_args()
    cases={g.name:g for g in inventory()}
    if args.csv:
        with args.csv.open('w') as stream:
            out=csv.writer(stream,lineterminator='\n')
            out.writerow('game side p1_stock p2_stock winner exact_plies id plies claim records receipt sha256'.split())
            for g in cases.values():
                for q in g.queries():
                    out.writerow(q.row())
    selected=cases if args.all else args.games
    if not selected and not args.csv:
        print(' '.join(cases))
    if args.lines:args.lines.mkdir(exist_ok=True,parents=True)
    for name in selected:
        game=cases[name]
        if args.lines and game.exact:
            with sp.Popen([args.folder/'variation'],stdin=sp.PIPE,stdout=sp.PIPE) as line:
                for query in game.queries():
                    query.run(args.folder,line.stdin)
                line.stdin.close()
                text=line.stdout.read().decode()
                if line.wait()!=0:raise ValueError(f'line extraction failed on {name}')
                w,h,k,p,moves=parse(text)
                replay(w,h,k,p,moves)
                if (w,h,k,p,len(moves))!=(game.n,game.n,(game.first,game.second),game.winner,game.bound):
                    raise ValueError(f'line does not match {name}')
                (args.lines/(name+'.moves')).write_text(text)
        else:
            for query in game.queries():
                query.run(args.folder)


if __name__=='__main__':
    main()
