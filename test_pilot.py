#!/usr/bin/env python3
"""Check the defensive ranking, then compare fresh proof searches on the same replies."""
import argparse, re, subprocess as sp, os
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile
from seven_order import check,play
from branches import joint
from pilot_hints import run
from strategy_hints import advise,encode

ROOT=tuple('d6h a5v b6h b4h f5h'.split())
MEMBERS=('c2v','c4v')
LIMIT=6500000

def validate(engine):
    n=0
    for line in ['','1','2 38','1 38 10 d2','2 35 10','2 38 12','2 2 10','1 37 10',
                 '2 38 10 d2','2 38 10 d3 d6','2 38 10 a2v a2h','2 38 10 a2h b2h',
                 '2 38 10 d7 d6','2 38 10 d2 d7','2 38 10 d2 g8','2 38 0 d2 a3v',
                 '2 4 10 d2 d6','2 38 10 d2 d6 d3 d5 d4 d3 d5 d2 d6 d1']:
        p=sp.run([engine],input=line+'\n',text=True,capture_output=True)
        check(p.returncode==2 and not p.stdout,line,p.returncode)
        n+=1
    for args in ['8','8 -1 13 4 2350 165 13','34 17 13 4 2350 165 13','8 17 3 4 2350 165 13',
                 '8 17 13 4 3 165 13','8 17 13 4 2350 165 131','8 17 13 4 x 165 13']:
        p=sp.run([engine,*args.split()],capture_output=True)
        check(p.returncode==2,args)
        n+=1
    # The runner can also be P1. Exhausted wall supplies and a terminal
    # defense must be handled without treating a pass as legal.
    for side,d,k,line in [(1,15,0,'d2'),(2,18,0,'d2 d6'),(2,22,2,'a2h b3h'),
                          (1,35,10,'b1v c1h f1h'),(1,35,10,'c1h e1h e2v')]:
        rows,v,t,report=run(engine,side,d,k,line.split(),[4,6,6,3,650,80,17])
        check(rows and v>0 and t>=0)
    rows,v,_,_=run(engine,2,38,10,'d2 d6 d3 d5 d4 d3 d5 d2 d6 c2'.split())
    check(v==0 and rows[0].move=='d7')
    print('Legal suggestions checked for both runners, including a forced finish and empty stock.')
    print('Malformed settings, histories and requests rejected',n)

def compare(engine,checker,settings,extra=None):
    cmd=[engine,'7','7','10','2','17','17',*joint.split()]
    cmd+='--preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --batch --member c2v --member c4v --prefer c2v --march 3 --march-first 1 --march-gap 3 --warm 8 --scout 4 --scout-start 4 --burst 65000 --top 3 --scout-ply 2 --spread-limit 20 --stats --display 2'.split()
    if settings!='default':cmd+=['--scout-first','1']
    if extra:cmd+=['--hints',extra]
    cmd+=['--limit',str(LIMIT),'--defer-mib','64','--proof','-','--line',*ROOT]
    with TemporaryFile() as logs, TemporaryFile() as receipts:
        with sp.Popen(cmd,stdout=sp.PIPE,stderr=logs) as s,sp.Popen([checker,'--watch-deny'],stdin=s.stdout,stdout=sp.PIPE,stderr=receipts) as v:
            s.stdout.close()
            _,code,used=os.wait4(s.pid,0)
            s.returncode=os.waitstatus_to_exitcode(code)
            output=v.communicate()[0].decode()
        logs.seek(0);log=logs.read().decode()
        receipts.seek(0);checked=receipts.read().decode()
    check(s.returncode==v.returncode==3,log[-600:],checked[-300:])
    m=re.fullmatch(r'INCOMPLETE records=(\d+)\n',output)
    check(m and checked.startswith('AUDIT 7x7 stock=10 target=P2 turns=17 sign=-1 total=56 prefix=3,70,1,13,11,'),output,checked[:140])
    valid={int(i):int(j) for i,j in re.findall(r'^COVER (\d+) .* reply=(-?\d+)',checked,re.M)}
    details=re.findall(r'^(DONE|OPEN) (\w+) id=(\d+) cost=(\d+)',log,re.M)
    check([m for _,m,*_ in details]==list(MEMBERS))
    nodes=solved=0
    for status,name,key,cost in details:
        check(encode(name,2)==int(key) and 0<int(cost)<=LIMIT)
        if status=='DONE':
            check(int(key) in valid)
            solved+=1
        nodes+=int(cost)
    cpu=used.ru_utime+used.ru_stime
    print(settings,'covered',solved,'of',len(details),'visits',nodes,'solver CPU',round(cpu,4),
          'records',m[1],'coverage',valid,flush=True)
    return solved,nodes,cpu

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--pilot',type=Path,default=Path('build/pilot'))
    arg.add_argument('--engine',type=Path,default=Path('build/seven/stream'))
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--small',action='store_true')
    opt=arg.parse_args()
    validate(opt.pilot)
    time=visits=0;hints=[]
    for move in MEMBERS:
        path=(*ROOT,move)
        candidates,n,t,log=run(opt.pilot,2,38,10,path)
        print(move,'top',candidates[0].move,'visits',n,'CPU',t,flush=True)
        check(candidates[0].move=={'c2v':'a3h','c4v':'a1h'}[move])
        time+=t;visits+=n
        for seq in candidates[0].hints(path):
            hints.extend(advise(play(seq[:-1],stock=10),seq[-1]))
    print('Pilot visits',visits,'ordering suggestions',len(hints),flush=True)
    if opt.small:return
    with TemporaryDirectory() as tmp:
        f=Path(tmp)/'moves.hints'
        f.write_text(''.join(i+'\n' for i in hints))
        baseline=compare(opt.engine,opt.verify,'default')
        control=compare(opt.engine,opt.verify,'later scout')
        solved,nodes,cpu=compare(opt.engine,opt.verify,'later scout and pilot',f)
        print('Pilot including ordering and search',visits+nodes,'visits and',round(cpu+time,4),'solver CPU seconds.')
        check(solved==2 and nodes+visits<baseline[1])
    print('Checked only the two specified branches. No complete game conclusion.')
if __name__=='__main__':main()
