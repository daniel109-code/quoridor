#!/usr/bin/env python3
"""Check all starts in which P1 places two walls while P2 advances or steps aside."""
import argparse,csv
from pathlib import Path
from collections import Counter
from extensions import request_lines
from doublewalls import histories
from seven_order import check,play,Position,CELLS,WALLS
from side_plan import Evidence
from early_plan import CheckRoot
from replay import replay

class Double(CheckRoot):
    def response(self,line,s):
        if (m:=self.choices.get((len(line),s))):return m
        if len(line)==3 and self.split>3:
            if s.pawns[1]=='d6':
                for m in ['d5','e6','c6']:
                    if s.apply(m):return m
            else:
                x,y=s.pawns[1]
                if s.apply(x+'6'):return x+'6'
        if len(line)==5 and self.split>5 and s.pawns[1]=='d5':
            if 'c4h' in s.walls:return 'e5'
            if 'd4h' in s.walls:return 'c5'
            return 'd4'
        return super().response(line,s)
    def assess(self):
        groups=histories(60,crosscheck=self.auditing)
        check(len(groups)==1313)
        reps={};ok=cases=0
        self.summary=[]
        for key,paths in groups.items():
            first=paths[0];q=play(first);check(q.normal()==key)
            proof=self.verify(first,q)
            if proof:
                ok+=1;cases+=len(paths)
            for path in paths:
                u=play(path)
                check(u.normal()==key)
                if self.auditing:replay(7,7,5,2,path,complete=False)
                self.summary.append([*path,'checked' if proof else 'open',' '.join(first),int(q!=u)])
            reps[key]=proof
        print('Positions',ok,'of',len(groups),'histories',cases,'of',len(self.summary))
        print('Distinct positions',len(self.memo),'expanded replies',self.edges,'classes',dict(self.classes))
        print('Open leaves',len(self.unsolved),dict(Counter((p,len(s.walls)) for p,s in self.unsolved)),flush=True)
        check(len(self.summary)==4920 and (not self.unsolved)==(cases==4920))
        return cases==4920

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    for key in ('folder','choices','recipe'):arg.add_argument('--'+key,type=Path,nargs='*',default=[])
    arg.add_argument('--branch',nargs='*',default=[])
    arg.add_argument('--split',type=int,default=5)
    for key in ('draft','reports','audit','tables'):arg.add_argument('--'+key,action='store_true')
    for key in ('csv','summary','queue'):arg.add_argument('--'+key,type=Path)
    opt=arg.parse_args()
    facts=Evidence()
    check(not opt.reports or opt.draft)
    if opt.draft:print('DRAFT. Counts for scheduling only.')
    if opt.reports:facts.reports(opt.verify)
    for branch in opt.branch:facts.branch(branch,opt.verify,draft=opt.draft)
    for folder in opt.folder:facts.load(folder,opt.verify,draft=opt.draft)
    if opt.tables:
        from opening_plan import tables
        tables(facts,opt.verify,opt.draft)
    facts.recipes(opt.recipe,opt.engine,opt.verify,opt.draft)
    print('Additional files',facts.files,'claims',facts.amount,flush=True)
    facts.index()
    plan=Double(facts,[line for p in opt.choices for line in request_lines(p)],opt.split,opt.audit or not opt.draft)
    ok=plan.assess()
    plan.save(opt.csv,opt.queue)
    if opt.summary:
        with opt.summary.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['first_wall','P2','second_wall','status','representative','reflected'])
            w.writerows(sorted(plan.summary))
    if not ok or opt.draft:raise SystemExit(3)
    print('Complete. P2 wins by ply 60 if P1 uses a wall on each of the first two turns.')
if __name__=='__main__':main()
