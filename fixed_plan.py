#!/usr/bin/env python3
"""Replay an opening proof with the selected P2 choices and explicit evidence.

The choice list supplies a strategy to try. All claimed terminal wins, actions,
transpositions and reply sets are checked afresh. With --draft, evidence is
used for scheduling without a fresh replay and no result is certified.
"""
import argparse
from pathlib import Path
from extensions import request_lines
from early_plan import CheckRoot
from three_plan import four
from side_plan import Evidence
from seven_order import check,play

class Fixed(CheckRoot):
    def response(self,line,s):
        return self.choices.get((len(line),s))

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    for option in ['folder','choices','recipe']:
        arg.add_argument('--'+option,nargs='+',type=Path,default=[])
    arg.add_argument('--branch',nargs='+',default=[])
    arg.add_argument('--start',action='append',default=[])
    arg.add_argument('--deadline',type=int,default=60)
    arg.add_argument('--draft',action='store_true')
    arg.add_argument('--three',action='store_true')
    for key in ('csv','queue'):arg.add_argument('--'+key,type=Path)
    opt=arg.parse_args()
    facts=Evidence()
    if opt.draft:print('DRAFT. Counts for scheduling only.',flush=True)
    if opt.three:four(facts,opt.verify,opt.draft)
    for entry in opt.branch:facts.branch(entry,opt.verify,draft=opt.draft)
    for folder in opt.folder:facts.load(folder,opt.verify,draft=opt.draft)
    if opt.three:facts.three(opt.draft)
    facts.recipes(opt.recipe,opt.engine,opt.verify,opt.draft)
    facts.index()
    plan=Fixed(facts,[line for p in opt.choices for line in request_lines(p)],1,not opt.draft,opt.deadline)
    starts=[tuple(s.split()) for s in opt.start or ['']]
    for s in starts:check(len(s)%2==0 and not play(s).who)
    status=[plan.root(s) for s in starts]
    print('Additional files',facts.files,'and claims',facts.amount)
    print('Positions',len(plan.memo),'expanded replies',plan.edges,'evidence',dict(plan.classes))
    print('Open leaves',len(plan.unsolved),flush=True)
    plan.save(opt.csv,opt.queue)
    if not all(status) or opt.draft:raise SystemExit(3)
    print(f'ACCEPT P2 win by ply {opt.deadline} after each opening listed.')
if __name__=='__main__':main()
