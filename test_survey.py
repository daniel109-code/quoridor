#!/usr/bin/env python3
"""Compare the same capped defense search with and without wall ranking."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryFile
import re, os, subprocess as sp
from branches import joint
from seven_order import Position, check
from strategy_hints import encode

TUNE = [('f4h','c6v','c4h d4v'), ('d2h','c6v','f2v'), ('e4h','c6v','e7 c4v b3v e2h')]
HOLD = [('e2h','b6h','c4h e4h d3h e3h b2h c4v e4v f4v d3v f3v a2v c2v d2v f2v')]

def compare(engine,checker,group,limit):
    total=len(' '.join(t[-1] for t in group).split())
    solved=[0,0]
    for extra in [False,True]:
        effort=seconds=records=0
        for wall,reply,members in group:
            line=['d6h',wall,reply]
            position=Position(stock=(10,10))
            for m in line:position=position.apply(m)
            args=joint.split()+'--preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --march 3 --march-first 1 --march-gap 3 --warm 8 --stats --display 1'.split()
            args+=['--hints',f'hints/survey-{wall}.hints','--limit',str(limit)]
            if extra:args+=['--scout','4']
            for m in members.split():
                check(position.apply(m))
                args+=['--member',m]
            with TemporaryFile() as logs, TemporaryFile() as match:
                engine_cmd=[engine,'7','7','10','2','18','18',*args,'--proof','-','--line',*line]
                with sp.Popen(engine_cmd,stdout=sp.PIPE,stderr=logs) as s,sp.Popen([checker,'--watch-deny'],stdin=s.stdout,stdout=sp.PIPE,stderr=match) as v:
                    s.stdout.close()
                    # wait4 records generator CPU time separately from the verifier.
                    _,code,used=os.wait4(s.pid,0)
                    s.returncode=os.waitstatus_to_exitcode(code)
                    answer=v.communicate()[0].decode()
                logs.seek(0);log=logs.read().decode()
                match.seek(0);receipts=match.read().decode()
            check(s.returncode==v.returncode==3,log[-600:],receipts[-500:])
            count=re.fullmatch(r'INCOMPLETE records=(\d+)\n',answer)
            check(count and 'target=P2 turns=18 sign=-1' in receipts,answer)
            details=re.findall(r'^(DONE|OPEN) (\w+) id=(\d+) cost=(\d+)',log,re.M)
            check([m for _,m,*_ in details]==members.split(),details)
            answers={int(i):int(j) for i,j in re.findall(r'^COVER (\d+) .* reply=(-?\d+)',receipts,re.M)}
            for state,m,i,c in details:
                effort+=int(c)
                check(int(i)==encode(m,2) and int(c)<=limit)
                if state=='DONE':
                    check(int(i) in answers)
                    solved[extra]+=1
            cpu=used.ru_utime+used.ru_stime
            seconds+=cpu
            records+=int(count[1])
            print('Rank' if extra else 'Base',wall,reply,'checked',','.join(m for st,m,_,_ in details if st=='DONE') or 'none',
                  'records',count[1],f'CPU {cpu:.3f}',flush=True)
        print('Rank' if extra else 'Base',f'{solved[extra]}/{total}',effort,'visits',records,'records',f'solver CPU {seconds:.3f} s',flush=True)
    check(solved[1]>solved[0],solved)

def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument('--engine',type=Path,default=Path('build/seven/stream'))
    arg.add_argument('--verify',type=Path,default=Path('build/verify'))
    arg.add_argument('--full',action='store_true')
    opt=arg.parse_args()
    base=[opt.engine,'7','7','10','2','18','18']
    bad=[['--scout','4'],['--narrow','5','--scout','0'],['--narrow','5','--scout','6'],['--scout','4','--narrow','5','--loop']]
    for name,value in [('burst','0'),('spread-limit','41'),('top','9'),('scout-start','1'),('scout-ply','17'),('scout-start','5'),('scout-first','3'),('scout-first','-1')]:
        bad.append(['--narrow','5','--scout','4','--'+name,value])
    for args in bad:
        res=sp.run(base+args,capture_output=True)
        check(res.returncode==2 and not res.stdout,args,res.returncode)
    print(len(bad),'invalid parameter combinations rejected',flush=True)
    if opt.full:
        compare(opt.engine,opt.verify,TUNE,5850000)
        compare(opt.engine,opt.verify,HOLD,5850000)
    else:
        compare(opt.engine,opt.verify,[TUNE[1]],950000)
if __name__=='__main__':main()
