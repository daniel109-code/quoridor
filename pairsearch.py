#!/usr/bin/env python3
"""Generate compact, separately verified two-wall subgame certificates."""
from pathlib import Path
import argparse, csv
import subprocess as sp
from tempfile import TemporaryDirectory
import re
from time import ctime
from shlex import join
from doublewalls import check, parse, validate

def run(opt,n,row,folder):
    line=row['prefix'].split()
    moves=row['P1_next'].split()
    d=opt.ply//2-len(line)//2
    label=f'{opt.round:02}-{n:02}-'+(line[-2] if line else 'start')
    if opt.first_wall:label='first-'+label
    output=folder/(label+'.qb.zst')
    if output.exists():
        valid,_=validate(output,opt.tools/'verify',opt.ply,free_path=opt.first_wall)
        print(label,'already checked',len(valid))
        return
    print('BEGIN',label,*line,len(moves),ctime(),flush=True)
    cmd=[opt.tools/'streamwide','7','7','5','2',str(d),str(d)]
    cmd+='--bits 18 --slots 32 --order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --positive --loop --escape 25000 --batch --warm 12'.split()
    if opt.hints:cmd+=['--hints',opt.hints]
    for m in moves:cmd+=['--member',m]
    tmp=opt.work/f'pair-{opt.ply}-{label}'
    cmd+=['--limit',str(opt.limit),'--stats','--write-hints',str(tmp)+'.hints','--hint-cost','650','--proof','-',*(['--line',*line] if line else [])]
    cmd=list(map(str,cmd))
    tmp.with_suffix('.cmd').write_text(join(cmd)+'\n')
    with TemporaryDirectory(dir=opt.work) as path:
        raw=Path(path)/'input.zst'
        ids=Path(path)/'ids'
        index=Path(path)/'index'
        sub=Path(path)/'chosen.zst'
        with tmp.with_suffix('.log').open('wb') as log:
            solver=sp.Popen(cmd,stdout=sp.PIPE,stderr=log)
            zipper=sp.Popen(['zstd','-q','-1','-o',raw],stdin=solver.stdout)
            solver.stdout.close()
            check(zipper.wait()==0)
            rc=solver.wait()
            check(rc==3,rc,tmp)
        unzip=sp.Popen(['zstd','-qdc',raw],stdout=sp.PIPE)
        verify=sp.run([opt.tools/'verify','--watch-win'],stdin=unzip.stdout,capture_output=True)
        unzip.stdout.close()
        check(unzip.wait()==0)
        verdict=re.fullmatch(rb'INCOMPLETE records=([0-9]+)\n',verify.stdout)
        check(verify.returncode==3 and verdict,verify.stderr[-250:])
        records=int(verdict[1])
        local=parse(opt.ply,verify.stderr.decode(),records,free_path=opt.first_wall)
        wanted=set(moves)&local.keys()
        if not wanted:
            print('EMPTY',label,'missing',*moves,flush=True)
            return
        selected=sorted({local[m][3] for m in wanted})
        ids.write_text(' '.join(map(str,selected))+'\n')
        unzip=sp.Popen(['zstd','-qdc',raw],stdout=sp.PIPE)
        mark=sp.run([opt.tools/'reduce','mark-set',index,ids],stdin=unzip.stdout,check=True)
        unzip.stdout.close()
        check(unzip.wait()==0)
        unzip=sp.Popen(['zstd','-qdc',raw],stdout=sp.PIPE)
        reduce=sp.Popen([opt.tools/'reduce','copy-set',index],stdin=unzip.stdout,stdout=sp.PIPE)
        unzip.stdout.close()
        zipper=sp.Popen(['zstd','-q','-5','-o',sub],stdin=reduce.stdout)
        reduce.stdout.close()
        check(zipper.wait()==reduce.wait()==unzip.wait()==0)
        verified,k=validate(sub,opt.tools/'verify',opt.ply,free_path=opt.first_wall)
        check(wanted<=verified.keys()<=local.keys())
        check(all(tuple(line)==verified[m][1][:-1] for m in wanted))
        sub.replace(output)
        print('END',label,len(wanted),'of',len(moves),records,'to',k,'claims',output.stat().st_size,
              'bytes, missing',*sorted(set(moves)-wanted),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('ply',type=int,choices=(54,60))
    p.add_argument('queue',type=Path)
    p.add_argument('--folder',type=Path)
    p.add_argument('--work',type=Path,default=Path('scratch'))
    p.add_argument('--tools',type=Path,default=Path('build'))
    p.add_argument('--hints',type=Path)
    p.add_argument('--first-wall',action='store_true',help='answer P1 walls at any stage of a pawn-only opening')
    p.add_argument('--limit',type=int,default=6500000)
    p.add_argument('--round',type=int,default=1)
    p.add_argument('--first',type=int,default=0)
    p.add_argument('--last',type=int)
    opt=p.parse_args()
    folder=opt.folder or Path(f'certificates/first-{opt.ply}' if opt.first_wall else f'certificates/pairs-{opt.ply}')
    folder.mkdir(exist_ok=True,parents=True)
    opt.work.mkdir(exist_ok=True,parents=True)
    with opt.queue.open() as f:
        rows=[r for r in csv.DictReader(f) if int(r['P1_walls'])==(1 if opt.first_wall else 2) and int(r['target_ply'])==opt.ply]
    for n,r in list(enumerate(rows))[opt.first:opt.last]:
        run(opt,n,r,folder)

if __name__=='__main__':main()
