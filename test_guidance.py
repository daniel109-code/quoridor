#!/usr/bin/env python3
"""Check optional move suggestions, partial openings and reflected claims on 7×7."""
from argparse import ArgumentParser
import re
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory
import hashlib

def check(ok,*args):
    if not ok: raise ValueError(*args)

def run(k,p,d,win,opts,line=(),*,audit=False,partial=False,receipt=False):
    cmd=[str(args.bin/'streamwide'),'7','7',str(k),str(p),str(d),str(d),*flags]
    if win:cmd+=['--positive','--loop','--escape','25000']
    cmd+=opts.split()+['--proof','-']
    if line:cmd+=['--line',*line]
    checkcmd=[str(args.verify)]
    if audit:checkcmd+=['--watch-win' if win else '--watch-deny']
    with TemporaryDirectory() as tmp:
        log=Path(tmp)/'log'
        with log.open('wb') as f:
            solver=sp.Popen(cmd,stdout=sp.PIPE,stderr=f)
            checker=sp.Popen(checkcmd,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
            digest=hashlib.sha256()
            for buf in iter(lambda:solver.stdout.read(1<<18),b''):
                digest.update(buf)
                checker.stdin.write(buf)
            solver.stdout.close()
            checker.stdin.close()
            result=checker.stdout.read().decode().strip()
            progress=checker.stderr.read().decode().splitlines()
            checker.stdout.close()
            checker.stderr.close()
            rc0,rc1=solver.wait(),checker.wait()
        log=log.read_text()
    check(rc0==rc1==(3 if partial else 0),rc0,rc1,cmd,log[-800:],progress[-2:])
    if partial:
        check(result.startswith('INCOMPLETE records=') and 'INCOMPLETE' in log)
    elif not line:
        kind='WIN' if win else 'NO_WIN_WITHIN_BOUND'
        check(re.fullmatch(f'ACCEPT 7x7 stock={k} target=P{p} plies={d*2+p-2} {kind} records=[0-9]+',result),result)
    else:
        check(result.startswith('ACCEPT_BRANCH 7x7') and (' WIN ' in result)==win,result)
    if audit:
        check(progress[0].startswith('AUDIT 7x7') and progress[-1].startswith('COVERED '),progress[-2:])
        if not partial:check(progress[-1].endswith(' missing='),progress[-1])
    if receipt:print(result,digest.hexdigest())
    return {int(t.split()[1]) for t in progress if t.startswith('COVER ')},digest.hexdigest(),log

if __name__=='__main__':
    a=ArgumentParser(description=__doc__)
    a.add_argument('--bin',type=Path,default=Path('build'))
    a.add_argument('--verify',type=Path,default=Path('build/verify'))
    a.add_argument('--large',action='store_true')
    args=a.parse_args()
    flags=('--bits 18 --slots 32 --order --forward-hints --local --shift --sibling --trim --exclude '
           '--bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3').split()
    warm='--batch --warm 15 --fold --similar 3'
    for k,d in ((1,8),(2,11),(3,15)):
        for p,t,yes in ((1,d-1,False),(2,d,True)):
            full,_,lg=run(k,p,t,yes,warm,audit=True,receipt=True)
            check(len(full)==75 and lg.count('TRY ')==38,len(full),lg.count('TRY '))
            group,_,_=run(k,p,t,yes,warm+' --member c1 --member a1v',audit=True,partial=True)
            # Generalized claims may incidentally settle other replies.
            wanted=({130,132,64,69} if p==1 else {172,174,94,99})
            check(wanted<=group<=full,group,wanted)
        run(k,2,d-1,False,'--similar 3',receipt=True)
    with TemporaryDirectory() as folder:
        path=Path(folder)/'skip.txt'
        # Intentionally exclude the winning player's whole subgame after
        # d2. No such input is allowed to supply a proof at the root.
        code=1+3+38*128+(2<<14)+(2<<19)+(1<<24)
        path.write_text(f'0 0 {code} -11\n')
        without,_,_=run(2,2,11,True,warm+' --avoid '+str(path),audit=True,partial=True)
        check(len(without)==74 and 166 not in without,len(without),without)
        print('A deliberately wrong exclusion left d2 missing and the checker reported an incomplete proof.')
        # An arbitrary unvisited exclusion does not affect a positive proof.
        path.write_text('0 0 1 -11\n')
        run(2,2,11,True,warm+' --avoid '+str(path),audit=True,receipt=True)
    if args.large:
        flags[1]='19'
        for extra in ('',' --similar 3'):
            _,digest,log=run(4,2,21,True,'--hints hints/7-7-4-42.hints'+extra,receipt=True)
            print(re.search(r'^plies=.*?nodes=\d+',log,re.M).group())
            print(next((s for s in log.splitlines() if s.startswith('similar ')),'Default ordering.'))
    print('All checks passed.')
