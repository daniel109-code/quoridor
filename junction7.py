#!/usr/bin/env python3
"""Check a strategy that reaches a specific five-ply position or forces a P2 win.

The implication has a single explicit premise. Nothing is assumed about
which side can force a win at that position. Use opening_plan.py for a
conclusive proof with no remaining positions.
"""
import argparse,csv
from pathlib import Path
from itertools import permutations
from seven_order import check,play,audit,Position
from replay import replay
from order_gate import finish_now
from side_plan import Evidence
from opening_plan import foundations,load
from joined_opening import additional,read_names
from extensions import request_lines
from fixed_plan import Fixed

prefix='d2 d6 d3 d5 b2h'
def arrivals():
    paths=[]
    for wall in ('b2h','e2h'):
        for first,second,third in permutations(('d2','d3',wall)):
            path=(first,'d6',second,'d5',third)
            if path.index('d3')<path.index('d2'):continue
            replay(7,7,5,2,path,complete=False)
            check(play(path).normal()==play(prefix.split()).normal())
            paths.append(path)
    check(len(paths)==len(set(paths))==6)
    return paths

def assess(facts,opt):
    target=play(prefix.split())
    check(target==Position(('d3','d5'),(4,5),1,('b2h',)))
    choices=list(request_lines(Path(opt.stem+'.lines')))
    plan=Fixed(facts,choices,1,not opt.draft or opt.audit,64)
    needed=(5,target.normal())
    for line in arrivals():
        for i in (1,3):
            s=play(line[:i])
            check(not finish_now(s) and not facts.match(s,(65-i)//2))
            check(plan.response(line[:i],s)==line[i],line,i)
        check(plan.response(line,play(line)) is None)
    root=Position()
    possible=dict(root.legal())
    check(audit(root,())==len(possible)==75)
    statuses={}
    for m,s in possible.items():
        statuses[m]=plan.verify((m,),s)
        print(m,'win' if statuses[m] else 'unresolved position reachable',flush=True)
    check({m for m,x in statuses.items() if not x}=={'d2','b2h','e2h'})
    check(set(plan.unsolved)=={needed})
    check(play(plan.unsolved[needed]).normal()==needed[1])
    check(plan.classes['missing']==1)
    if opt.output:
        opt.output.mkdir(parents=True,exist_ok=True)
        plan.save(opt.output/'junction-evidence.csv',opt.output/'junction.needs')
        with (opt.output/'junction7.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['opening','forced_termination_or_position','histories'])
            for m,ok in statuses.items():
                w.writerow([m,'P2 by ply 64' if ok else 'P2 by ply 64 or specified position',
                            ' | '.join(' '.join(t) for t in arrivals() if t[0]==m)])
    print('Distinct positions',len(plan.memo),'expanded replies',plan.edges,'counts',dict(plan.classes))
    if opt.draft:
        print('DRAFT. Proof streams must be checked before accepting this reduction.')
        raise SystemExit(3)
    print('LOCAL' if opt.checked else 'ACCEPT','P2 can force a win by ply 64 or reach the position after',prefix,'up to reflection.')
    print('Only b2h, d2, e2h can reach it under this strategy. Its value has not been assumed.')

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--verify',type=Path,default=Path('build/verify'))
    arg.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    arg.add_argument('--stem',default='junction')
    arg.add_argument('--output',type=Path)
    arg.add_argument('--checked',nargs='+',type=Path,help='local trusted prior replays only')
    arg.add_argument('--checkpoint',type=Path)
    arg.add_argument('--local-branches',nargs=2,type=Path,metavar=('LOG','STAMP'),
                     help='trusted local check_streams.py replay and matching branch fingerprint')
    arg.add_argument('--draft',action='store_true')
    arg.add_argument('--audit',action='store_true',help='check moves even for a draft')
    opt=arg.parse_args()
    check(not (opt.checked and opt.draft))
    check(not opt.local_branches or opt.checked)
    opt.manifest=Path(opt.stem+'.manifest')
    names=read_names(opt.manifest)
    if opt.draft:print('DRAFT. Earlier results assumed for scheduling only.')
    if opt.checked:print('LOCAL. Assumes the listed prior replay transcripts.')
    facts=Evidence()
    foundations(facts,opt.verify,opt.draft)
    if opt.draft:load(facts,opt)
    else:additional(facts,names,opt)
    assess(facts,opt)
if __name__=='__main__':main()
