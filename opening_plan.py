#!/usr/bin/env python3
"""Verify a set of first moves in the 7x7 game with five walls each.

A successful fresh run rechecks all evidence in the manifest, then visits
every legal P1 move below the selected P2 strategy. A draft can only report
remaining work. There is no assumption of a winning strategy at other roots.
"""
from pathlib import Path
import argparse, csv, sys, tempfile, subprocess as sp
from collections import Counter
from seven_order import Position, play, check, audit
from seven_progress import reflected
from extensions import request_lines
from side_plan import Evidence
from three_plan import four
from fixed_plan import Fixed
from replay import replay

def tables(facts,verify,draft):
    with tempfile.TemporaryDirectory() as work:
        for tool,name in [('center_pairs.py','center-pairs.csv'),('rush_winners.py','rush-winners.csv')]:
            path=Path(name) if draft else Path(work,name)
            if not draft:
                sp.run([sys.executable,tool,'--verify',str(verify),'--csv',str(path)],check=True)
            with path.open() as stream:
                rows=list(csv.DictReader(stream))
            if name=='center-pairs.csv':
                check(len(rows)==4920)
                for r in rows:
                    facts.register(tuple(r['moves'].split()),r['P2_response'],'center-pairs',int(r['record'] or 0),int(r['target_ply']))
            else:
                check(len(rows)==66)
                for r in rows:
                    if r['winner']=='P2':
                        facts.register(tuple(r['history'].split()),r['P2'],'rush-winners',int(r['record']),60)

def foundations(facts,verify,draft):
    four(facts,verify,draft)
    for name in ['back','turn','over-c1h','over-d1h']:
        facts.branch('7-7-5-60.'+name,verify,draft=draft)
    facts.load(Path('certificates/three-60'),verify,draft=draft)
    facts.three(draft)
    tables(facts,verify,draft)

def load(facts,opt):
    names=opt.manifest.read_text().splitlines()
    check(len(set(names))==len(names) and all(names))
    for name in names:
        if name.startswith('7-7-5-'):
            facts.branch(name,opt.verify,draft=opt.draft)
        elif name.startswith('recipes/'):
            facts.recipes([Path(name)],opt.engine,opt.verify,opt.draft)
        else:
            raise ValueError(name)
    print('Additional streams',facts.files,'claims',facts.amount,flush=True)
    facts.index()

def check_moves(facts,opt):
    deadline=getattr(opt,"deadline",60)
    fixed=Fixed(facts,[line for p in opt.choices for line in request_lines(p)],1,not opt.draft or getattr(opt,"audit",False),deadline)
    root=Position()
    legal=dict(root.legal())
    check(not root.who and audit(root,())==len(legal)==75)
    goals=set(opt.moves.read_text().split()) if opt.moves else set(legal)
    check(goals and goals<=legal.keys())
    rows=[]
    for move,state in legal.items():
        if move not in goals:continue
        replay(7,7,5,2,[move],complete=False)
        success=fixed.verify((move,),state)
        rows.append((move,'covered' if success else 'missing'))
        print('P1',move,rows[-1][-1],'pending positions',len(fixed.unsolved),flush=True)
    fixed.save(opt.csv,opt.queue)
    if opt.summary:
        with opt.summary.open('w') as stream:
            w=csv.writer(stream,lineterminator='\n')
            w.writerow(['opening','status']);w.writerows(rows)
    n=sum(status=='covered' for _,status in rows)
    print('Distinct positions',len(fixed.memo),'expansions',fixed.edges,'sources',dict(fixed.classes))
    print('First moves covered',n,'of',len(goals),'tested out of',len(legal),'legal openings. Open leaves',len(fixed.unsolved),flush=True)
    if opt.draft or n!=len(goals):raise SystemExit(3)
    check(not fixed.unsolved)
    status='LOCAL' if getattr(opt,'local',False) else 'ACCEPT'
    print(status,f'P2 can force a win by ply {deadline} against the',n,'listed first moves.')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify',type=Path,default=Path('build/verify'))
    parser.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--choices',nargs='+',type=Path,required=True)
    parser.add_argument('--deadline',type=int,default=60)
    parser.add_argument('--draft',action='store_true')
    parser.add_argument('--audit',action='store_true',help='check all move lists even during a draft')
    for key in ('moves','csv','queue','summary'):
        parser.add_argument('--'+key,type=Path)
    opt=parser.parse_args()
    if opt.draft:print('DRAFT only. Earlier receipts are used to estimate coverage.',flush=True)
    facts=Evidence()
    foundations(facts,opt.verify,opt.draft)
    load(facts,opt)
    check_moves(facts,opt)

if __name__=='__main__':main()
