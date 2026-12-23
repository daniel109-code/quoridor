#!/usr/bin/env python3
"""Check an opening strategy from the starting position or after legal prefixes.

A draft may use provisional tables for scheduling. A conclusive run reads
the proof streams through the separate checker and expands every exception.
"""
from pathlib import Path
import argparse, csv
from collections import Counter
from three_plan import Facts, Plan, four
from seven_order import Position, play, check, audit, CELLS, WALLS
from extensions import request_lines
from replay import replay
from order_gate import finish_now

class Earlier(Facts):
    def index(self):
        # Include the positions immediately before a winning P2 move.
        # Prove these by forward replay reaching an already proved P1 turn.
        self.reach={}
        def add(pred,action,r,t):
            check(pred.apply(action)==t)
            key=pred
            if key not in self.reach or self.reach[key][0].turns>r.turns:
                self.reach[key]=r,action
        for t,r in self.by_state.items():
            if t.who:continue
            if t.stock[1]<5:
                stock=(t.stock[0],t.stock[1]+1)
                for w in t.walls:
                    pred=Position(t.pawns,stock,1,tuple(i for i in t.walls if i!=w))
                    add(pred,w,r,t)
            end=t.pawns[1]
            x,y=CELLS[end]
            for z,(u,v) in CELLS.items():
                if z in t.pawns or not v or abs(u-x)+abs(v-y)>2:continue
                pred=Position((t.pawns[0],z),t.stock,1,t.walls)
                if pred.apply(end)==t:add(pred,end,r,t)

    def match(self,s,left):
        if r:=self.direct(s,left):return r,'direct'
        if s in self.reach:
            r,m=self.reach[s]
            if r.turns<left:return r,'P2 to same position '+m
        return super().match(s,left)

    def reports(self,verifier):
        # No raw streams here. Used to prioritize the next jobs, never to
        # print a successful end-to-end verification.
        from opening_book import read_all
        n=0
        for ln,m,path,j,target in read_all(verifier,False):
            self.register(tuple(ln),m,str(path),int(j),target)
            n+=1
        print('Scheduling only. Read',n,'existing receipts.',flush=True)

class CheckRoot(Plan):
    def response(self,line,s):
        if (m:=self.choices.get((len(line),s))):return m
        if not s.walls:
            x,y=s.pawns[1]
            m=x+str(int(y)-1)
            if m==s.pawns[0]:m=x+str(int(y)-2)
            return m
        if len(line)==1 and line[0] in ('c6h','d6h'):
            return 'e7' if line[0]=='c6h' else 'c7'
        if len(s.walls)>1:
            if len(line)!=9 or s.pawns[1]!='d3' or len(s.walls)>2:return
            if set(s.walls)&{'c1h','d1h'}:return
        if s.stock[1]<5 or s.pawns[1][0]!='d':return
        return super().response(line,s)

    def root(self,start=(),restriction='all'):
        s=play(start)
        check(s.who==0 and not finish_now(s))
        replay(7,7,5,2,start,complete=False)
        legal=list(s.legal())
        if self.auditing:check(len(legal)==audit(s,start))
        moves=[(m,q) for m,q in legal if restriction=='all' or (m in WALLS)==(restriction=='walls')]
        check(moves)
        ok=[]
        for m,q in moves:
            if self.verify((*start,m),q):ok.append(m)
        print('Start',*start,'P1 choices',len(ok),'of',len(moves),restriction,'open',*(m for m,q in moves if m not in ok),flush=True)
        return len(ok)==len(moves)

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--folder',type=Path,nargs='*',default=[])
    arg.add_argument('--choices',nargs='*',type=Path,default=[])
    arg.add_argument('--branch',nargs='*',default=[])
    arg.add_argument('--start',action='append',default=[])
    arg.add_argument('--only',choices=['all','walls','pawns'],default='all')
    arg.add_argument('--split',type=int,default=11)
    arg.add_argument('--draft',action='store_true')
    arg.add_argument('--reports',action='store_true')
    arg.add_argument('--four',action='store_true')
    arg.add_argument('--csv',type=Path)
    arg.add_argument('--queue',type=Path)
    arg.add_argument('--audit',action='store_true')
    opt=arg.parse_args()
    check(not opt.reports or opt.draft,'reports require --draft')
    facts=Earlier()
    if opt.draft:print('DRAFT. No end-to-end claim.')
    if opt.four:four(facts,opt.verify,opt.draft)
    if opt.reports:facts.reports(opt.verify)
    for key in opt.branch:facts.branch(key,opt.verify,draft=opt.draft)
    for folder in opt.folder:facts.load(folder,opt.verify,draft=opt.draft)
    print('Extra streams',facts.files,'and claims',facts.amount,flush=True)
    facts.index()
    plan=CheckRoot(facts,[line for path in opt.choices for line in request_lines(path)],opt.split,opt.audit or not opt.draft)
    status=[plan.root(tuple(x.split()),opt.only) for x in opt.start or ['']]
    print('Distinct positions',len(plan.memo),'expanded replies',plan.edges,'classes',dict(plan.classes))
    print('Open leaves',len(plan.unsolved),dict(Counter((p,len(s.walls)) for p,s in plan.unsolved)),flush=True)
    plan.save(opt.csv,opt.queue)
    if opt.draft or not all(status):raise SystemExit(3)
    print('Complete. P2 wins by ply 60 against the specified choices.')
if __name__=='__main__':main()
