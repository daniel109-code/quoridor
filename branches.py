#!/usr/bin/env python3
"""Replay conditional claims from completed opening lines, independent of start-position results."""
from pathlib import Path
from dataclasses import dataclass
from contextlib import contextmanager
import argparse
import csv
import hashlib
import re
import shlex
import subprocess as sp


@dataclass(frozen=True)
class Branch:
    key: str
    line: str
    reply: str
    win: bool
    options: str
    prior: str=''

    def dependencies(self):
        return ['zstd','-qdc',*(f'certificates/{name}.live.qb.zst' for name in self.prior.split())] if self.prior else []

    @contextmanager
    def solver(self,folder):
        if not self.prior:
            with sp.Popen(self.command(folder),stdout=sp.PIPE) as solver:
                yield solver
            return
        with sp.Popen(self.dependencies(),stdout=sp.PIPE) as data:
            with sp.Popen(self.command(folder),stdin=data.stdout,stdout=sp.PIPE) as solver:
                data.stdout.close()
                yield solver
            if data.wait()!=0:
                raise ValueError(f'could not read input proof {self.prior}')

    def request(self):
        n,h,k,t = map(int,self.key.split('.')[0].split('-'))
        player=2-t%2
        before=len(self.line.split())
        used=(before+2-player)//2
        left=(t+1)//2-used
        if n!=h or left<1 or (((before%2+1)==player)==self.win)!=bool(self.reply):
            raise ValueError(f'bad prefix or horizon {self.key}')
        return n,k,player,t,left

    def encoded(self):
        n,_,p,_,_=self.request()
        def encode(s):
            col=ord(s[0])-97
            row=int(s[1])-1
            if len(s)==2:
                return 128+col+n*(row if p==1 else n-1-row)
            return col+(n-1)*(row if p==1 else n-2-row)+(64 if s[2]=='v' else 0)
        return ','.join(str(encode(t)) for t in self.line.split())

    def expected(self):
        n,k,p,t,d=self.request()
        sign='WIN' if self.win else 'NO_WIN_WITHIN_BOUND'
        return fr'ACCEPT_BRANCH {n}x{n} stock={k} target=P{p} turns_left={d} {sign} records=(\d+) line={self.encoded()}'

    def command(self,folder):
        n,k,p,t,d=self.request()
        exe=folder/('streamwide' if self.win or '--trim-steps' in self.options else 'stream')
        cmd=[str(exe),*map(str,[n,n,k,p,d,d]),*self.options.split()]
        for _ in self.prior.split():cmd+=['--include-proof','-']
        return cmd+['--hints',f'hints/{self.key}.hints','--proof','-','--line',*self.line.split()]

    def run(self,folder):
        with self.solver(folder) as solver:
            self.check_stream(folder,solver)

    def check_stream(self,folder,solver,*,verifier=None):
        check=[str(verifier or folder/'verify')]
        digest=hashlib.sha256()
        try:
            with sp.Popen(check,stdin=sp.PIPE,stdout=sp.PIPE) as checker:
                for block in iter(lambda:solver.stdout.read(1<<18),b''):
                    checker.stdin.write(block)
                    digest.update(block)
                checker.stdin.close()
                verdict=checker.stdout.read().decode().strip()
                if checker.wait()!=0:
                    raise RuntimeError(f'checker rejected {self.key}')
            if solver.wait()!=0 or not re.fullmatch(self.expected(),verdict):
                raise ValueError(f'invalid receipt for {self.key} {verdict}')
            if digest.hexdigest()!=self.digest():
                raise ValueError(f'checked a different stream for {self.key}')
            print(verdict,flush=True)
            return int(re.fullmatch(self.expected(),verdict)[1])
        finally:
            solver.stdout.close()
            if solver.poll() is None:solver.terminate()
            solver.wait()

    def digest(self):
        f=Path(f'results/proof-{self.key}.raw.sha256')
        value=f.read_text().split()[0]
        if not re.fullmatch('[a-f0-9]{64}',value):
            raise ValueError(f'bad digest {f}')
        return value

    def row(self):
        receipt=Path(f'results/verify-{self.key}.log')
        match=re.fullmatch(self.expected(),receipt.read_text().strip())
        if not match:
            raise ValueError(f'invalid receipt {receipt}')
        n,k,p,t,d=self.request()
        return [self.key,n,k,self.line,self.reply,'P'+str(p),d,t,'win by' if self.win else 'cannot force by',match[1],str(receipt),self.digest()]


wall='--bits 21 --slots 1024 --trim --sibling --bulk 1 --exclude --bridge 7 --miss 20 --ahead 7'
wide=('--bits 22 --slots 64 --order --forward-hints --local --shift --sibling --trim --exclude '
      '--bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --positive --loop --escape 25000')
small=wide.replace('--bits 22 --slots 64','--bits 21 --slots 48')
joint=('--bits 19 --slots 176 --trim --narrow 16 --sibling --miss 18 --bulk 1 --exclude --bridge 7 '
       '--plan 1 --mix 40 --reuse-wall 7 --relay 15 --colors 7 --refuge 15 --all-prior 15 '
       '--ahead 8 --threshold 9 --quick 7 --setup 2 --setup-last 8 --pivot-last 9')
tiny=small.replace('--bits 21 --slots 48','--bits 20 --slots 40')+' --refuge 15 --fuse 3'
stretch=small.split(' --positive')[0].replace('--bits 21 --slots 48','--bits 17 --slots 16')+' --refuge 15 --fuse 3 --similar 3'
run=joint+' --preempt 3 --sprint 1'
march=joint.replace('bits 19 --slots 176','bits 18 --slots 144').replace('miss 18','miss 17')+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 120 --limit 15800000 --march 3'
pace=march+' --march-first 1 --march-gap 3'
fastgoal=stretch.split(' --similar')[0].replace('bits 17 --slots 16','bits 15 --slots 16')+' --limit 2850000'
inventory=[
    Branch('7-7-10-38.a4h-close','d6h a4h b6h','',False,joint+' --preempt 3 --sprint 4 --slack 2 --pace 150 --pool 15 --batch --prefer b3v --warm 12 --limit 52600000'),
    Branch('7-7-10-38.b4h-run-f6v','d6h b4h b6h b5v e5h e4v f6v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer a3v --warm 12 --limit 12750000'),
    Branch('7-7-10-38.b4h-fasten-e5h','d6h b4h b6h b5v e5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer e4v --warm 12 --limit 23500000','7-7-10-38.b4h-run-f6v'),
    Branch('7-7-10-38.b4h-step-e5h','d6h b4h b6h c4v e5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer e1v --warm 12 --limit 29750000'),
    Branch('7-7-10-38.b4h-link-b6h','d6h b4h b6h','',False,joint+' --preempt 3 --sprint 4 --slack 2 --pace 150 --pool 15 --batch --prefer c4v --warm 12 --limit 49600000','7-7-10-38.b4h-step-e5h 7-7-10-38.b4h-fasten-e5h'),
    Branch('7-7-10-38.c4h-close','d6h c4h b6h','',False,joint+' --preempt 3 --sprint 4 --slack 2 --pace 150 --pool 15 --batch --prefer c3v --warm 12 --limit 52600000'),
    Branch('7-7-10-38.e4h-step-d3h','d6h e4h c6v e7 d3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer f7 --warm 12 --limit 28450000'),
    Branch('7-7-10-35.b6h-c3v-b2h','d2 d2h b6h f6h c3v b2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer c2 --warm 12 --limit 14850000'),
    Branch('7-7-10-35.b6h-c6v-b2h','d2 d2h b6h f6h c6v b2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer c2 --warm 12 --limit 14850000'),
    Branch('7-7-10-35.b6h-link-f6h','d2 d2h b6h f6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer c3v --warm 12 --limit 19750000','7-7-10-35.b6h-c3v-b2h 7-7-10-35.b6h-c6v-b2h'),
    Branch('7-7-10-38.e4h-hop-f3h','d6h e4h c6v c4v f5h e7 f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer f4v --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 17250000'),
    Branch('7-7-10-35.e6h-d1-b1h','d2 d2h e6h c2v d1 b1h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer d2 --warm 12 --limit 17250000'),
    Branch('7-7-10-35.e6h-f3h-c6h','d2 d2h e6h c2v f3h c6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer e2 --warm 12 --limit 17250000'),
    Branch('7-7-10-35.e6h-link-c2v','d2 d2h e6h c2v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 150 --batch --prefer d1 --warm 12 --limit 19750000','7-7-10-35.e6h-d1-b1h 7-7-10-35.e6h-f3h-c6h'),
    Branch('7-7-10-38.e4h-link-f5h','d6h e4h c6v c4v f5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 29750000','7-7-10-38.e4h-hop-f3h'),
    Branch('7-7-10-38.e4h-slow-f3h','d6h e4h c6v b3v f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 26750000'),
    Branch('7-7-10-35.a1v-block-c2v','d2 d2h a1v c2v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e2 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 14150000'),
    Branch('7-7-10-35.a3v-d1-c6h','d2 d2h a3v c2v d1 c6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 12350000'),
    Branch('7-7-10-35.a3v-link-c2v','d2 d2h a3v c2v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d1 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000','7-7-10-35.a3v-d1-c6h'),
    Branch('7-7-10-38.e4h-d5h-f3h','d6h e4h c6v d5h f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000'),
    Branch('7-7-10-38.e4h-e2h-f3h','d6h e4h c6v e2h f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000'),
    Branch('7-7-10-35.b3v-d1-c6h','d2 d2h b3v c2v d1 c6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 12350000'),
    Branch('7-7-10-38.e4h-e1h-d3h','d6h e4h c6v e1h d3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000'),
    Branch('7-7-10-35.b3v-b5v-f5h','d2 d2h b3v c2v b5v f5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e2 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 15450000'),
    Branch('7-7-10-38.e4h-d2v-f3h','d6h e4h c6v d2v f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000'),
    Branch('7-7-10-35.b3v-link-c2v','d2 d2h b3v c2v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d1 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000','7-7-10-35.b3v-d1-c6h 7-7-10-35.b3v-b5v-f5h'),
    Branch('7-7-10-38.e4h-e1v-d2h','d6h e4h c6v e1v d2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000'),
    Branch('7-7-10-38.e4h-f1v-d3h','d6h e4h c6v f1v d3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000'),
    Branch('7-7-10-35.d2h-link','d2 d2h','',False,joint+' --preempt 3 --sprint 4 --pool 3 --slack 1 --pace 750 --batch --prefer e4h --warm 12 --limit 47750000','7-7-10-35.b6h-link-f6h 7-7-10-35.e6h-link-c2v 7-7-10-35.a1v-block-c2v 7-7-10-35.a3v-link-c2v 7-7-10-35.b3v-link-c2v'),
    Branch('7-7-10-38.e4h-close-c6v','d6h e4h c6v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 45850000','7-7-10-38.e4h-step-d3h 7-7-10-38.e4h-link-f5h 7-7-10-38.e4h-slow-f3h 7-7-10-38.e4h-d5h-f3h 7-7-10-38.e4h-e2h-f3h 7-7-10-38.e4h-e1h-d3h 7-7-10-38.e4h-d2v-f3h 7-7-10-38.e4h-e1v-d2h 7-7-10-38.e4h-f1v-d3h'),
    Branch('7-7-10-38.f4h-c4h-d3h','d6h f4h c6v c4h d3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000'),
    Branch('7-7-10-38.f4h-d4v-f2h','d6h f4h c6v d4v f2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000'),
    Branch('7-7-10-38.f4h-close-c6v','d6h f4h c6v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 45850000','7-7-10-38.f4h-c4h-d3h 7-7-10-38.f4h-d4v-f2h'),
    Branch('7-7-10-38.d2h-f2v-f3h','d6h d2h c6v f2v f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 19750000'),
    Branch('7-7-10-38.d2h-close-c6v','d6h d2h c6v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 12 --limit 45850000','7-7-10-38.d2h-f2v-f3h'),
    Branch('7-7-10-38.e2h-rank-b6h','d6h e2h b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d3v --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 15850000 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20'),
    Branch('7-7-10-36.d3h-d2v-f4h-f5h-e2h','d6h d3h c6v c4v f1h d2v f4h f5h e2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 3 --pace 17500 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 150000 --spread-limit 32 --limit 7750000'),
    Branch('7-7-10-38.e1h-f3h-d3v-b6h','d6h e1h f3h d3v b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 150000 --spread-limit 32 --limit 8950000'),
    Branch('7-7-10-38.d1h-rank-b6h','d6h d1h b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer b3v --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 15850000 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20'),
    Branch('7-7-10-35.a1h-f1h-d3h','a1h c1h f1h d3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 15850000 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20'),
    Branch('7-7-10-38.e1h-close-f3h','d6h e1h f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d3v --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 45850000','7-7-10-38.e1h-f3h-d3v-b6h'),
    Branch('7-7-10-35.a1h-f1v-e4h','a1h c1h f1v e4h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 15850000 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20'),
    Branch('7-7-10-38.f5h-resist-f2v','d6h d3h c6v c4v f1h d2v f4h f5h f2v','',False,'--bits 19 --slots 40 --order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --fence 13 --batch --prefer e7 --warm 8 --limit 9675000 --defer-mib 192'),
    Branch('7-7-10-38.c6v-up-f4h','d6h c6v f4h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 4950000'),
    Branch('7-7-10-38.d3h-link-f4h','d6h d3h c6v c4v f1h d2v f4h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 3 --pace 17500 --batch --prefer f5h --march 3 --march-first 1 --march-gap 4 --warm 8 --limit 9850000 --defer-mib 192','7-7-10-38.f5h-resist-f2v'),
    Branch('7-7-10-38.d3h-link-f1h','d6h d3h c6v c4v f1h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2v --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 18550000 --defer-mib 192','7-7-10-38.d3h-link-f4h'),
    Branch('7-7-10-35.a1h-close-c1h','a1h c1h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 45850000','7-7-10-35.a1h-f1h-d3h 7-7-10-35.a1h-f1v-e4h'),
    Branch('7-7-10-38.d3h-link-c6v','d6h d3h c6v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer c4v --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 18550000 --defer-mib 192','7-7-10-38.d3h-link-f1h'),
    Branch('7-7-10-38.b6v-c5h-d2v-f3h','d6h b6v c5h d2v f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 150000 --spread-limit 32 --limit 11950000 --defer-mib 192'),
    Branch('7-7-10-38.b6v-close-c5h','d6h b6v c5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2v --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 18550000 --defer-mib 192','7-7-10-38.b6v-c5h-d2v-f3h'),
    Branch('7-7-10-38.b2v-trans-b6h','d6h b2v b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer a6v --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 29750000 --scout 4 --scout-start 4 --burst 95000 --top 4 --scout-ply 2 --spread-limit 32 --defer-mib 192'),
    Branch('7-7-10-35.c1h-e2v-b5h','c1h e1h e2v b5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 5350000 --defer-mib 192 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20'),
    Branch('7-7-10-35.c1h-close-e1h','c1h e1h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e2v --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 13500000 --defer-mib 192','7-7-10-35.c1h-e2v-b5h'),
    Branch('7-7-10-38.f6v-trans-c6v','d6h f6v c6v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 29750000 --scout 4 --scout-start 4 --burst 95000 --top 4 --scout-ply 2 --spread-limit 32 --defer-mib 192'),
    Branch('7-7-10-38.a5v-b6h-b3v-f5h','d6h a5v b6h b3v f5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 150000 --spread-limit 32 --limit 11950000 --defer-mib 192'),
    Branch('7-7-10-35.b1v-f1h-d3h','b1v c1h f1h d3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 7580000 --defer-mib 192 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20'),
    Branch('7-7-10-38.a5v-b4h-c2v-a3h','d6h a5v b6h b4h f5h c2v a3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 35000 --spread-limit 32 --limit 2385000 --defer-mib 192'),
    Branch('7-7-10-38.a5v-b6h-b5v-f5h','d6h a5v b6h b5v f5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 150000 --spread-limit 32 --limit 11950000 --defer-mib 192'),
    Branch('7-7-10-38.a5v-b4h-c4v-a1h','d6h a5v b6h b4h f5h c4v a1h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer e7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 35000 --spread-limit 32 --limit 2385000 --defer-mib 192'),
    Branch('7-7-10-38.a5v-link-b4h','d6h a5v b6h b4h f5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer c2v --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 13850000 --defer-mib 192','7-7-10-38.a5v-b4h-c2v-a3h 7-7-10-38.a5v-b4h-c4v-a1h'),
    Branch('7-7-10-35.b1v-f1v-d4h','b1v c1h f1v d4h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 7580000 --defer-mib 192 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20'),
    Branch('7-7-10-35.b1v-e2v-f4h','b1v c1h e2v f4h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 8 --limit 7580000 --defer-mib 192 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20'),
    Branch('7-7-10-38.a5v-close-b6h','d6h a5v b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer b3v --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 18550000 --defer-mib 192','7-7-10-38.a5v-b6h-b3v-f5h 7-7-10-38.a5v-link-b4h 7-7-10-38.a5v-b6h-b5v-f5h'),
    Branch('7-7-10-35.b1v-close-c1h','b1v c1h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer d2 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --limit 18050000 --defer-mib 192',' 7-7-10-35.b1v-f1h-d3h 7-7-10-35.b1v-f1v-d4h 7-7-10-35.b1v-e2v-f4h'),
    Branch('7-7-10-38.d5v-c2v-e4h','d6h d5v f3h c2v e4h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 1245000 --defer-mib 192'),
    Branch('7-7-10-38.d5v-f4v-d3h','d6h d5v f3h f4v d3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 1245000 --defer-mib 192'),
    Branch('7-7-10-38.d5v-c7-b6h','d6h d5v f3h c7 b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2825000 --defer-mib 192'),
    Branch('7-7-10-38.d5v-close-f3h','d6h d5v f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer c7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 4 --scout-ply 2 --spread-limit 32 --scout-first 1 --limit 22850000 --defer-mib 192','7-7-10-38.d5v-c2v-e4h 7-7-10-38.d5v-c7-b6h 7-7-10-38.d5v-f4v-d3h'),
    Branch('7-7-10-38.e3v-c5v-b6h','d6h e3v f3h c5v b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2355000 --defer-mib 192'),
    Branch('7-7-10-38.e3v-d2v-c4v-c2h','d6h e3v f3h d2v c6v c4v c2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 37500 --spread-limit 32 --top 4 --limit 1265000 --defer-mib 192'),
    Branch('7-7-10-38.e3v-c2v-d2h','d6h e3v f3h c2v d2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2350000 --defer-mib 192'),
    Branch('7-7-10-38.e3v-c4v-d2h','d6h e3v f3h c4v d2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2350000 --defer-mib 192'),
    Branch('7-7-10-38.e3v-d2v-d4h','d6h e3v f3h d2v d4h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2350000 --defer-mib 192'),
    Branch('7-7-10-38.e2v-c7-b6h','d6h e2v f3h c7 b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2875000 --defer-mib 192'),
    Branch('7-7-10-38.e3v-close-f3h','d6h e3v f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer c7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 4 --scout-ply 2 --spread-limit 32 --scout-first 1 --limit 22850000 --defer-mib 192','7-7-10-38.e3v-c2v-d2h 7-7-10-38.e3v-c4v-d2h 7-7-10-38.e3v-d2v-d4h 7-7-10-38.e3v-c5v-b6h'),
    Branch('7-7-10-38.e2v-c4v-a5h','d6h e2v f3h c4v a5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2875000 --defer-mib 192'),
    Branch('7-7-10-38.e2v-c4v-d2h','d6h e2v f3h c4v d2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2875000 --defer-mib 192'),
    Branch('7-7-10-38.f5v-f6h-b6h','d6h f5v f3h f6h b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2155000 --defer-mib 192'),
    Branch('7-7-10-38.f5v-fix-c7-b6h','d6h f5v f3h c7 b6h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-first 1 --burst 58000 --spread-limit 32 --top 4 --limit 3850000 --defer-mib 192'),
    Branch('7-7-10-38.f5v-fix-d3v-c6v','d6h f5v f3h d3v c6v','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-first 1 --burst 58000 --spread-limit 32 --top 4 --limit 4485000 --defer-mib 192'),
    Branch('7-7-10-38.f5v-d3v-b6v-b5h','d6h f5v f3h d3v f6h b6v b5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 37500 --spread-limit 32 --top 4 --limit 1485000 --defer-mib 192'),
    Branch('7-7-10-38.f5v-fix-c4v-d2h','d6h f5v f3h c4v d2h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-first 1 --burst 58000 --spread-limit 32 --top 4 --limit 4485000 --defer-mib 192'),
    Branch('7-7-10-38.e2v-c1v-d3h','d6h e2v f3h c1v d3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --burst 58000 --spread-limit 32 --top 4 --limit 2155000 --defer-mib 192'),
    Branch('7-7-10-38.e2v-close-f3h','d6h e2v f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer c7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 4 --scout-ply 2 --spread-limit 32 --scout-first 1 --limit 22850000 --defer-mib 192','7-7-10-38.e2v-c1v-d3h 7-7-10-38.e2v-c7-b6h 7-7-10-38.e2v-c4v-d2h'),
    Branch('7-7-10-38.f5v-close-f3h','d6h f5v f3h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --prefer c7 --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 4 --scout-ply 2 --spread-limit 32 --scout-first 1 --limit 22850000 --defer-mib 192','7-7-10-38.f5v-fix-c4v-d2h 7-7-10-38.f5v-fix-c7-b6h 7-7-10-38.f5v-f6h-b6h 7-7-10-38.f5v-fix-d3v-c6v'),
    Branch('7-7-10-38.a6h-link-c6v','d6h a6h c6v','',False,joint+' --preempt 3 --sprint 4 --slack 2 --pace 1000 --pool 15 --batch --prefer e7 --warm 12 --limit 68000000','7-7-10-38.a6h-link-f4h'),
    Branch('7-7-5-23.fastgoal','d2 d6 d3 d5 a6h d4 d5 d3 d6','c6h',False,fastgoal),
    Branch('7-7-5-25.fastgoal','d2 d6 d3 d5 a6h d4 d5 d3 d6','',True,fastgoal+' --positive'),
    Branch('7-7-10-38.a6h-link-f4h','d6h a6h c6v e7 f4h','',False,joint+' --preempt 3 --sprint 4 --slack 2 --pace 150 --pool 15 --batch --prefer c4v --warm 12 --limit 50500000','7-7-10-38.a6h-step-e5h'),
    Branch('7-7-10-38.a6h-step-e5h','d6h a6h c6v e7 f4h c4v e5h','',False,joint+' --preempt 3 --sprint 4 --pool 15 --slack 2 --pace 120 --march 3 --march-first 1 --march-gap 3 --batch --prefer e2v --warm 12 --limit 24000000'),
    Branch('7-7-10-38.a6h-march-c1v','d6h a6h c6v e7 f4h c4v f2h c1v','e5h',False,march),
    Branch('7-7-10-38.a6h-pace-c1v-e2h','d6h a6h c6v e7 f4h c4v e5h c1v','e2h',False,pace),
    Branch('7-7-10-38.a6h-pace-b1v-e2h','d6h a6h c6v e7 f4h c4v e5h b1v','e2h',False,pace),
    Branch('7-7-5-60.right','d2 d6 d3 d5 c3v d4 d2h d5h','',True,tiny.replace('bits 20','bits 19')+' --similar 3 --fence 13 --batch --prefer d5 --warm 12 --limit 35600000'),
    Branch('7-7-5-60.c1h-e5','d2 d6 d3 d5 c1h e5','',True,small+' --refuge 15 --fuse 3 --limit 1495000000'),
    Branch('7-7-5-60.c1v-hold-d6h','d2 d6 d3 d5 c1v d6h','',True,tiny+' --similar 3 --fence 13 --batch --prefer d3v --warm 12 --limit 67500000'),
    Branch('7-7-5-121.b2h-jump','d2 d6 d3 d5 b2h d4 d5','',True,tiny.replace('slots 40','slots 48')+' --similar 3 --fence 13 --batch --prefer c5h --warm 12 --limit 99750000'),
    Branch('7-7-5-59.b2h-jump','d2 d6 d3 d5 b2h d4 d5','',True,tiny.replace('slots 40','slots 48')+' --similar 3 --fence 13 --batch --prefer c5h --warm 12 --limit 27500000'),
    Branch('7-7-10-38.e7-break','d6h d3h c6v c4v f1h d2v f4h f5h e2h e7','',True,tiny.replace('slots 40','slots 48')+' --similar 3 --fence 13 --batch --warm 8 --limit 5250000'),
    Branch('7-7-5-60.back','c1 d6 c2 d5 c3 d4 d3v d3 c2h d4','',True,tiny.replace('bits 20','bits 19')+' --similar 3 --fence 13 --batch --prefer c4 --warm 12 --limit 58600000'),
    Branch('7-7-5-60.turn','c1 d6 c2 d5 c3 d4 d2v d3 d4 d2 c1h d3','',True,tiny.replace('bits 20','bits 19')+' --similar 3 --fence 13 --batch --prefer d5 --warm 12 --limit 56800000'),
    Branch('7-7-5-60.edge-trap','e1 d6 e2 d5 e3 d4 c3v d3 d2h f3 f2h','',False,stretch.replace('bits 17','bits 18')),
    Branch('7-7-9-36.e1h-sharp-1','d6h e1h b6h','',False,joint+' --preempt 3 --sprint 4 --slack 2 --pace 1000 --pool 15 --batch --prefer b3v --warm 12 --limit 56700000'),
    Branch('7-7-10-38.d5h-sharp-1','d6h d5h b6h','',False,joint+' --preempt 3 --sprint 4 --slack 2 --pace 1000 --pool 15 --batch --prefer b3v --warm 12 --limit 55500000'),
    Branch('7-7-10-38.f1h-attack-1','d6h f1h b6h','',False,joint+' --preempt 3 --sprint 4 --slack 1 --pace 750 --pool 3 --batch --prefer b3v --warm 12 --limit 67800000'),
    Branch('7-7-7-34.c1v-sustain-1','d6h c1v','b6h',False,joint+' --preempt 3 --sprint 4 --slack 3 --pace 1200 --pool 15'),
    Branch('7-7-7-34.a1v-side-66','d6h a1v','c6v',False,joint+' --preempt 3 --sprint 4 --slack 1'),
    Branch('7-7-5-60.trapped','d2 d6 d3 d5 c1h d4 d5 d3 d2v d2 a1h','',False,stretch),
    Branch('7-7-5-60.c3v-reply-f2h','d2 d6 d3 d5 c3v d4 d2h e3 f2h','',False,tiny.split(' --positive')[0].replace('bits 20','bits 19')+' --refuge 15 --fuse 3 --similar 3'),
    Branch('7-7-5-60.c3v-reply-c5v','d2 d6 d3 d5 c3v d4 d2h e3 c5v','',False,tiny.split(' --positive')[0].replace('bits 20','bits 19')+' --refuge 15 --fuse 3 --similar 3'),
    Branch('7-7-5-60.c3v-reply-d4','d2 d6 d3 d5 c3v d4 d2h e3 d4','',False,tiny.split(' --positive')[0].replace('bits 20','bits 19')+' --refuge 15 --fuse 3 --similar 3'),
    Branch('7-7-5-60.over-c1h','c1 d6 c2 d5 c3 d4 c1h d3 e3 f3','',True,tiny.replace('bits 20','bits 19')+' --similar 3 --batch --prefer e4 --warm 12 --limit 6500000'),
    Branch('7-7-5-60.over-d1h','c1 d6 c2 d5 c3 d4 d1h d3 e3 c3','',True,tiny.replace('bits 20','bits 19')+' --similar 3 --batch --prefer e4 --warm 12 --limit 6500000'),
    Branch('7-7-10-36.f1h-chain','d6h f1h','b6h',False,joint+' --preempt 3 --sprint 4 --slack 1'),
    Branch('7-7-10-36.f1h-carry','d6h f1h','b6h',False,joint+' --preempt 3 --sprint 4 --slack 1'),
    Branch('7-7-10-36.pivot-f6h','d6h f1h b6h c1v','f6h',False,joint+' --preempt 3 --sprint 4 --slack 1'),
    Branch('7-7-10-36.pivot-e6v','d6h f1h b6h c1v','e6v',False,joint+' --preempt 3 --sprint 4 --slack 1'),
    Branch('7-7-5-60.b3-final','c1 d6 b1 d5 b2 d4 b3 d3 c1h d2','',True,
           tiny.replace('slots 40','slots 48')+' --similar 3 --batch --prefer d2v --warm 12 --limit 136000000'),
    Branch('7-7-5-60.c2-final','c1 d6 b1 d5 b2 d4 c2 d3 c2h e3','',True,
           tiny.replace('slots 40','slots 48')+' --similar 3 --batch --prefer e2h --warm 12 --limit 136000000'),
    Branch('7-7-5-60.c4-final','c1 d6 c2 d5 c3 d4 c4 d3 d1h d2','',True,
           tiny.replace('slots 40','slots 48')+' --similar 3 --batch --prefer c2v --warm 12 --limit 136000000'),
    Branch('7-7-10-33.c2v','c2v','c1h',False,joint+' --preempt 3 --sprint 4'),
    Branch('7-7-10-33.d2h','d2h','b2h',False,joint+' --preempt 3 --sprint 4'),
    Branch('7-7-10-33.b2v','b2v','d1h',False,joint+' --preempt 3 --sprint 4'),
    Branch('7-7-10-36.f4h','d6h d5h b6h c6v f4h d4v','f2h',False,run),
    Branch('7-7-10-36.f3h','d6h d5h b6h c6v f3h d4v','c1h',False,run),
    Branch('7-7-10-33.b2v-d2h','b2v d1h d2h','f5h',False,run),
    Branch('7-7-10-36.c6v','d6h d5h b6h c6v','f3h',False,run),
    Branch('7-7-10-36.d6h-d5h','d6h d5h','b6h',False,run),
    Branch('7-7-5-54.b2h-jump','d2 d6 d3 d5 b2h d4 d5','',False,tiny.split(' --positive')[0]+' --refuge 15 --fuse 3 --similar 3'),
    Branch('7-7-10-37.race10','d6h d5h b6h c6v f4h d4v f2h d2v e3h f1h','',False,stretch.replace('bits 17','bits 18')),
    Branch('7-7-10-39.race10','d6h d5h b6h c6v f4h d4v f2h d2v e3h f1h','',False,stretch.replace('bits 17','bits 18')),
    Branch('7-7-10-41.race10','d6h d5h b6h c6v f4h d4v f2h d2v e3h f1h','',False,stretch.replace('bits 17','bits 18')),
    Branch('7-7-10-43.race10','d6h d5h b6h c6v f4h d4v f2h d2v e3h f1h','',False,stretch.replace('bits 17','bits 18')),
    Branch('7-7-10-45.race10','d6h d5h b6h c6v f4h d4v f2h d2v e3h f1h','',False,stretch.replace('bits 17','bits 18')),
    Branch('7-7-10-35.race10','d6h d5h b6h c6v f4h d4v f2h d2v e3h f1h','',False,stretch.replace('bits 17','bits 18')),
    Branch('7-7-10-36.race10','d6h d5h b6h c6v f4h d4v f2h d2v e3h f1h','d2',False,stretch),
    Branch('7-7-10-36.race8','d6h d5h b6h c6v f4h d4v f2h d2v','e1',False,stretch),
    Branch('7-7-5-54.c4h','d2 d6 d3 d5 c4h','e5',True,tiny+' --similar 3'),
    Branch('7-7-5-54.e5','d2 d6 d3 d5 c2h e5','',True,tiny),
    Branch('7-7-5-52.e5-d4','d2 d6 d3 d5 c2h e5 d4','',False,
        small.split(' --positive')[0]+' --refuge 15 --fuse 3 --batch --prefer e4'),
    Branch('7-7-5-54.e5-d4','d2 d6 d3 d5 c2h e5 d4','d4v',True,tiny),
    Branch('7-7-10-33.d2','d2','d2h',False,
        joint.replace('--bits 19 --slots 176','--bits 20 --slots 384').replace('--miss 18','--miss 19')),
    Branch('7-7-10-33.d2-c3v','d2 d2h c3v','b2h',False,joint),
    Branch('7-7-10-36.d6h-d4v','d6h c5h b6h d4v','e6v',False,joint+' --preempt 3'),
    Branch('6-6-5-41.center','d2 d5','d3',True,wide+' --refuge 15 --fuse 3'),
    Branch('9-9-5-60.center','e2 e8 e3 e7 e4 e6 e5','e4',True,small),
    Branch('8-8-5-55.center','e2 e7 e3 e6 e4 e5','e6',True,small),
    Branch('7-7-5-52.center','d2 d6 d3 d5 d4','d3',True,wide),
    Branch('7-7-5-52.delay','d2 d6 d3 d5','c2h',False,
        small.split(' --positive')[0]+' --refuge 15 --fuse 3'),
    Branch('9-9-10-41.d2v','d2v','d1h',False,wall+' --narrow 13 --plan 1 --mix 40 --quick 3'),
    Branch('9-9-10-43.e2','e2','d2h',False,wall+' --narrow 10'),
    Branch('9-9-10-44.d8h-b7v','d8h b7v','e8v',False,
        '--bits 20 --slots 512 --narrow 14 --miss 19 --trim --sibling --bulk 1 --exclude --bridge 7 --ahead 7 --plan 1 --mix 40 --quick 3'),
    Branch('9-9-10-44.d8h-e7v','d8h e7v','f8h',False,
        '--bits 21 --slots 512 --narrow 10 --miss 20 --trim --sibling --bulk 1 --exclude --bridge 7'),
]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=Path('build'))
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--show',action='store_true')
    parser.add_argument('keys',nargs='*')
    args=parser.parse_args()
    if args.csv:
        rows=[b.row() for b in inventory]
        with args.csv.open('w') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow('id size walls_each prefix first_reply target turns_left total_plies claim records receipt sha256'.split())
            writer.writerows(rows)
    indexed={b.key:b for b in inventory}
    if set(args.keys)-set(indexed):parser.error('unknown opening key')
    if args.show:
        for b in inventory:
            if args.keys and b.key not in args.keys:continue
            if b.prior:print(shlex.join(b.dependencies()),'|',end=' ')
            print(shlex.join(b.command(args.folder)),'|',shlex.quote(str(args.folder/'verify')))
    if not args.show:
        for name in args.keys:indexed[name].run(args.folder)
    if not (args.show or args.keys or args.csv):
        for name in indexed:print(name)

if __name__=='__main__':main()
