#!/usr/bin/env python3
"""Check the first P1 wall on ply five after two noncentral pawn turns.

P2 plays d6 and d5. The three possible P1 locations up to reflection
are b1, c2 and d1. The single other location, d3, is kept separate.
"""
from pathlib import Path
import argparse, csv, json
from collections import Counter
import subprocess as sp
from types import SimpleNamespace
from seven_order import check,Position,CELLS,WALLS,play,audit
from seven_progress import reflected
from extensions import request_lines
from early_plan import Earlier,CheckRoot
from three_plan import Plan, four
from first_reuse import read_transcript
import replay_set
from replay import replay

def after_two():
    starts={}
    def walk(path,s):
        if len(path)==4:
            check(not s.who and not s.walls)
            starts.setdefault(s.normal(),[]).append(path)
            return
        if s.who:
            m='d6' if len(path)==1 else 'd5'
            q=s.apply(m)
            check(q)
            walk((*path,m),q)
        else:
            q=list(s.legal())
            check(audit(s,path)==len(q))
            for m,t in q:
                if m in CELLS:walk((*path,m),t)
    walk((),Position())
    check({s.pawns for s in starts}=={(m,'d5') for m in ['b1','c2','d1','d3']})
    check(sum(map(len,starts.values()))==10)
    for s in starts:
        for path in starts[s]:
            replay(7,7,5,2,path,complete=False)
            check(play(path).normal()==s)
    return starts

class Evidence(Earlier):
    def three(self,draft=False):
        """Close the later first-wall frontier before the earlier search."""
        self.index()
        plan=Plan(self,request_lines(Path('three-choices.lines')),9,not draft)
        check(plan.run(),'unfinished three-turn proof')
        # A row derived from all replies proves both this position and
        # the P1 turn after the displayed move. Only register these after
        # the entire independent induction above has closed.
        n=0
        for path,m,kind,_,_,_ in plan.rows:
            if kind=='all replies' or kind.startswith('P2 to same position '):
                check(m)
                self.register(tuple(path.split()),m,'three7',0,60)
                n+=1
        # The previous proof covers the third P1 pawn move itself. For
        # each such move P2 follows tree(). A first wall on turn seven
        # was covered above, a pawn on turn seven by four(). Register
        # neither the earlier decisions nor the states before P1's third
        # turn, where placing a wall is still a separate obligation.
        from pawnfront import tree
        pawn=0
        for path,act,reply,over,multiplicity in tree(not draft)[1]:
            if len(path)!=4:continue
            check(not over and len(act)==2 and len(reply)==2)
            self.register((*path,act),reply,'three7-pawn',0,60)
            pawn+=multiplicity
        print('Reused',n,'P2 choices and',pawn,'third pawn moves from three turns',flush=True)

    def recipes(self,folders,engine,verify,draft=False):
        for folder in folders:
            data=json.loads((folder/'recipe.json').read_text())
            check(data.get('stock',5)==5 and data['target']%2==0 and data['target']<=180 and data['sign']==1)
            if draft:
                keys=list(request_lines(folder/'games.lines'))
                rows=list(read_transcript(folder/'matches.log',keys,data['target'],complete=True))
                n=data['records']
            else:
                rows,n=replay_set.run(SimpleNamespace(engine=engine,verify=verify),folder)
            check(len(rows)==data['answers'])
            for line,move,file,number,end in rows:
                self.register(line,move,str(file),number,end)
            self.files+=1;self.amount+=n
            print('Recipe',folder,n,'claims',len(rows),'positions',flush=True)

class Side(CheckRoot):
    def response(self,line,s):
        if (m:=self.choices.get((len(line),s))):return m
        if len(line)==5 and s.pawns[1]=='d5':
            if 'c4h' in s.walls:return 'e5'
            if 'd4h' in s.walls:return 'c5'
        return super().response(line,s)
    def assess(self,center=False):
        starts=after_two()
        count=total=0
        self.summary=[]
        for s,paths in sorted(starts.items()):
            if (s.pawns[0]=='d3')!=center:continue
            base=paths[0];prior=play(base);check(prior.normal()==s)
            moves=list(prior.legal())
            if self.auditing:check(audit(prior,base)==len(moves))
            check(sum(k in WALLS for k,q in moves)==72)
            solved={}
            for m,q in moves:
                if m in WALLS:solved[m]=self.verify((*base,m),q)
            for path in paths:
                u=play(path)
                check(u==prior or u==prior.flip())
                for m,ok in solved.items():
                    a=m if u==prior else reflected(m)
                    check(u.apply(a).normal()==prior.apply(m).normal())
                    if self.auditing:replay(7,7,5,2,[*path,a],complete=False)
                    self.summary.append([' '.join(path),a,'checked' if ok else 'open'])
            count+=len(paths)*sum(solved.values())
            total+=len(paths)*len(solved)
            print('Pawns',s.pawns,'orders',len(paths),'covered',sum(solved.values()),'of',len(solved),'open',*(m for m in solved if not solved[m]),flush=True)
        check(total==(72 if center else 648))
        print('Histories covered',count,'of',total,'distinct positions',len(self.memo),'expanded replies',self.edges)
        print('Open leaves',len(self.unsolved),dict(Counter((p,len(s.walls)) for p,s in self.unsolved)),flush=True)
        check((not self.unsolved)==(count==total))
        return count==total

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    arg.add_argument('--folder',type=Path,nargs='*',default=[])
    arg.add_argument('--choices',nargs='*',type=Path,default=[])
    arg.add_argument('--recipe',nargs='*',type=Path,default=[])
    arg.add_argument('--branch',nargs='*',default=[])
    arg.add_argument('--split',type=int,default=11)
    for key in ('draft','reports','four','three','center','audit'):arg.add_argument('--'+key,action='store_true')
    for key in ('csv','summary','queue'):arg.add_argument('--'+key,type=Path)
    opt=arg.parse_args()
    facts=Evidence()
    check(not opt.reports or opt.draft)
    if opt.draft:print('DRAFT. Counts for scheduling only.')
    if opt.four or opt.three:four(facts,opt.verify,opt.draft)
    if opt.reports:facts.reports(opt.verify)
    for branch in opt.branch:facts.branch(branch,opt.verify,draft=opt.draft)
    for folder in opt.folder:facts.load(folder,opt.verify,draft=opt.draft)
    if opt.three:facts.three(opt.draft)
    facts.recipes(opt.recipe,opt.engine,opt.verify,opt.draft)
    print('Additional files',facts.files,'claims',facts.amount,flush=True)
    facts.index()
    plan=Side(facts,[line for p in opt.choices for line in request_lines(p)],opt.split,opt.audit or not opt.draft)
    ok=plan.assess(opt.center)
    plan.save(opt.csv,opt.queue)
    if opt.summary:
        with opt.summary.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow(['first_four_plies','first_wall','status'])
            w.writerows(sorted(plan.summary))
    if not ok or opt.draft:raise SystemExit(3)
    print('Complete. P2 wins by ply 60 against the specified starts.')
if __name__=='__main__':main()
