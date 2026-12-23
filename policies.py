#!/usr/bin/env python3
"""Check or reproduce table-derived strategy pairs and their example lines."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess as sp
from tempfile import TemporaryDirectory
import replay

fields='id width height walls_each winner exact_plies proof turns records pawn_replies wall_replies finishes distances max_walls max_lead sha256 file'.split()
def require(value,*args):
    if not value:raise ValueError(*args)

def check(b,game,paths,line):
    w,h,k=map(int,game.split('-'))
    table=Path('results',game+'.txt').read_text().splitlines()
    require(table[0]==f'width={w} height={h} walls={k}',game)
    name,winner,t=table[1].split()
    require(name=='root' and winner in ('P1','P2'),table[1])
    plies=int(t)
    info=replay.parse(line.read_text())
    require(info[:4]==(w,h,k,int(winner[1])) and len(info[-1])==plies,game)
    replay.replay(*info)
    require(f'{info[-1][0]} {winner} {plies}' in table,game)
    for label,file in zip(['upper','lower'],paths):
        raw=sp.check_output(['zstd','-qdc',file])
        upper=label=='upper'
        turns=(plies+1)//2-int(not upper)
        sign=1 if upper else -1
        require(raw.split(b'\n',1)[0].decode()==f'QPC1 {w} {h} {k} {winner[1]} {sign} {turns}',file)
        verb='WIN' if upper else 'NO_WIN_WITHIN_BOUND'
        verdict=sp.check_output([b/'checkplan'],input=raw).decode().strip()
        match=re.fullmatch(fr'ACCEPT_POLICY {w}x{h} stock={k} target={winner} turns={turns} {verb} '
                           r'records=(\d+) pawn_replies=(\d+) wall_replies=(\d+) finishes=(\d+) '
                           r'distances=(\d+) max_walls=(\d+) max_lead=(\d+)',verdict)
        require(match,verdict)
        print(verdict,flush=True)
        yield [game,w,h,k,winner,plies,label,turns,*map(int,match.groups()),sha256(raw).hexdigest(),
               f'certificates/plan-{game}-{label}.qpc.zst']

def compressed(paths,raws):
    for dst,src in zip(paths,raws):
        require(not dst.exists(),dst)
        sp.run(['zstd','-q','-6',src,'-o',dst],check=True)

def do(args,game):
    w,h,k=map(int,game.split('-'))
    files=[Path('certificates',f'plan-{game}-{label}.qpc.zst') for label in ('upper','lower')]
    sample=Path('policy-lines',game+'.moves')
    if not (args.rerun or args.save):
        return list(check(args.bin,game,files,sample))
    with TemporaryDirectory() as work:
        root=Path(work)
        staged=[root/p.name for p in files]
        line=root/sample.name
        if args.adopt:
            raws=[args.adopt[0],args.adopt[1]]
            line=args.adopt[2]
        else:
            raws=[]
            data=root/'layers'
            exact=sp.check_output([args.bin/'pack/exact',str(w),str(h),str(k),str(args.threads)],
                         env={**os.environ,'Q_KEEP':str(data)})
            require(exact==Path('results',game+'.txt').read_bytes(),game,'exhaustive solver disagrees')
            for sign in [1,-1]:
                path=root/f'{sign}.qpc'
                env=os.environ.copy()
                env.pop('Q_LINE',None)
                if sign==1:env['Q_LINE']=str(line)
                with path.open('xb') as f:
                    sp.run([args.bin/'policy',str(w),str(h),str(k),data,str(sign),'8','0'],
                           stdout=f,check=True,env=env)
                raws.append(path)
        compressed(staged,raws)
        rows=list(check(args.bin,game,staged,line))
        for p,q,row in zip(files,staged,rows):
            if p.exists():
                require(sha256(sp.check_output(['zstd','-qdc',p])).hexdigest()==row[-2],p,'different stream')
            elif not args.save:raise FileNotFoundError(p)
        if sample.exists():require(sample.read_bytes()==line.read_bytes(),sample,'different line')
        elif not args.save:raise FileNotFoundError(sample)
        if args.save:
            for p,q in zip(files+[sample],staged+[line]):
                if not p.exists():
                    p.parent.mkdir(parents=True,exist_ok=True)
                    with p.open('xb') as f:f.write(q.read_bytes())
        return rows

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--threads',type=int,default=1)
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--rerun',action='store_true',help='compute again and compare with the stored certificates')
    group.add_argument('--save',action='store_true',help='write new certificates after checking them')
    parser.add_argument('--adopt',nargs=3,metavar=('UPPER','LOWER','LINE'),type=Path,
                        help='take two raw policy streams and one example line from an earlier run')
    parser.add_argument('games',nargs='*',help='width-height-stock, defaults to all stored pairs')
    args=parser.parse_args()
    if args.adopt and (len(args.games)!=1 or not args.save):parser.error('--adopt needs --save and one game')
    if args.save and not args.games:parser.error('give the games to save')
    games=args.games or sorted([p.name[5:-14] for p in Path('certificates').glob('plan-*-upper.qpc.zst')],
                                key=lambda s:tuple(map(int,s.split('-'))))
    require(games and len(set(games))==len(games),'no games or duplicate game')
    rows=[row for game in games for row in do(args,game)]
    if args.csv:
        with args.csv.open('w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(fields)
            writer.writerows(rows)
    print(f'{len(games)} pairs, {sum(r[8] for r in rows):,} records, '
          f'{sum(r[9]+r[10] for r in rows):,} explicit replies, {sum(r[5] for r in rows[::2])} plies replayed.')

if __name__=='__main__':main()
