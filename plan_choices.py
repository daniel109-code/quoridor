#!/usr/bin/env python3
"""Compare multiple reply plans and list remaining proof obligations on 7x7.

This is scheduling guidance only. Run the separate proof checker on all
selected sources to make a result conclusive.
"""
from pathlib import Path
from collections import Counter,defaultdict
import argparse, csv
from early_plan import Earlier, CheckRoot, four
from three_plan import reflect
from seven_order import Position, play, check, WALLS
from extensions import request_lines
from order_gate import finish_now
from side_plan import Evidence

def canonical(s):
    f=s.flip()
    return (s,False) if s<=f else (f,True)

def twist(m,f):
    return reflect((m,))[0] if f else m

class Rank(CheckRoot):
    def __init__(self,facts,options,split,losses,deadline=60):
        super().__init__(facts,[],split,deadline=deadline)
        self.policy=defaultdict(dict)
        self.losses=losses
        self.cost={}
        self.decisions={}
        self.rankings=[]
        self.hardest=10**14
        for line in options:
            q=play(line[:-1])
            check(q.who and not finish_now(q) and q.apply(line[-1]),line)
            k,f=canonical(q)
            a=twist(line[-1],f)
            # A suggestion also makes sense at an earlier occurrence of
            # that board. Reusing it at every later occurrence can trace a
            # loop and outlive its own deadline.
            self.policy[k][a]=max(self.policy[k].get(a,0),len(line)-1)

    def evaluate(self,line,s):
        t=len(line)
        check(t%2 and t<self.deadline and s.who)
        k,f=canonical(s)
        key=t,k
        if key in self.cost:return self.cost[key]
        left=self.deadline//2-t//2
        if finish_now(s) or self.facts.match(s,left):
            value=(0,0)
        elif left==1 or self.losses.get(k,0)>=left:
            value=(self.hardest,1)
        else:
            actions=[twist(m,f) for m,last in self.policy.get(k,{}).items() if t<=last]
            normal=super().response(line,s)
            if normal and normal not in actions:actions.append(normal)
            scores=[]
            for m in actions:
                q=s.apply(m)
                if not q or finish_now(q) or k.stock[1]<1 and m in WALLS:continue
                subtotal,n=0,0
                for a,p in q.legal():
                    cost,leaves=self.evaluate((*line,m,a),p)
                    subtotal+=cost;n+=leaves
                scores.append((subtotal,n,m))
                if not subtotal:break
            if scores:
                scores.sort()
                cost,n,m=scores[0]
                self.decisions[key]=twist(m,f)
                if len(actions)>1:self.rankings.append((line,scores))
                value=cost,n
            else:
                value=6**sum(k.stock),1
        self.cost[key]=value
        return value

    def choose(self,line,s):
        k,f=canonical(s)
        v=self.decisions.get((len(line),k))
        return twist(v,f) if v else None

    def response(self,line,s):
        return self.choose(line,s)

    def suggest(self,root):
        s=play(root)
        for m,q in s.legal():self.evaluate((*root,m),q)
        print('Ranked',len(self.cost),'states, selected',len(self.decisions),'moves, compared',len(self.rankings),'groups.',flush=True)

    def write(self,base):
        self.save(Path(str(base)+'.csv'),Path(str(base)+'.needs'))
        with Path(str(base)+'.lines').open('w') as f:
            for path,move,kind,*_ in self.rows:
                if kind in ('all replies','incomplete replies'):print(path,move,file=f)
        with Path(str(base)+'.scores').open('w') as f:
            for path,table in sorted(self.rankings,key=lambda r:(len(r[0]),r[0])):
                print(*path,'::',*(f'{m}={n}({cost})' for cost,n,m in table),file=f)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--choices',nargs='*',type=Path,default=[])
    parser.add_argument('--folder',nargs='*',type=Path,default=[])
    parser.add_argument('--split',type=int,default=11)
    parser.add_argument('--start',action='append',default=[])
    parser.add_argument('--branch',nargs='*',default=[])
    parser.add_argument('--verify',type=Path,default=Path('build/verify'))
    parser.add_argument('--deny',nargs='*',type=Path,default=[Path('certificates/deny-60')])
    parser.add_argument('--recipe',nargs='*',type=Path,default=[])
    parser.add_argument('--deadline',type=int,default=60)
    parser.add_argument('--blocked',nargs='*',type=Path,default=[],help='discard proposed winning paths at any deadline, for scheduling only')
    parser.add_argument('--lost',nargs='*',type=Path,default=[],help='discard proposed winning routes through listed P2 turns')
    parser.add_argument('--tables',action='store_true')
    parser.add_argument('--no-reports',action='store_true',
                        help='omit standalone search logs and plan using replayable inputs only')
    opt=parser.parse_args()
    facts=Evidence()
    print('DRAFT guidance only. No proof certificate issued.',flush=True)
    four(facts,opt.verify,True)
    if not opt.no_reports:facts.reports(opt.verify)
    for name in opt.branch:facts.branch(name,opt.verify,draft=True)
    for folder in opt.folder:facts.load(folder,opt.verify,draft=True)
    facts.recipes(opt.recipe,None,opt.verify,True)
    if opt.tables:
        for r in csv.DictReader(open('center-pairs.csv')):
            facts.register(tuple(r['moves'].split()),r['P2_response'],'center-pairs',int(r['record'] or 0),int(r['target_ply']))
        for r in csv.DictReader(open('rush-winners.csv')):
            if r['winner']=='P2':
                facts.register(tuple(r['history'].split()),r['P2'],'rush-winners',int(r['record']),60)
        facts.three(True)
    facts.index()
    options=[line for file in opt.choices for line in request_lines(file)]
    losses={}
    for folder in opt.deny:
        for path in sorted(folder.glob('*.lines')):
            for seq in request_lines(path):
                q=play(seq)
                if q.who:losses[q.normal()]=30-len(seq)//2
    for path in opt.lost:
        for seq in request_lines(path):
            q=play(seq)
            check(q.who,seq)
            losses[q.normal()]=max(losses.get(q.normal(),0),30-len(seq)//2)
    for path in opt.blocked:
        for seq in request_lines(path):
            q=play(seq)
            check(q.who,seq)
            losses[q.normal()]=90
    roots=[tuple(string.split()) for string in opt.start or ['']]
    rank=Rank(facts,options,opt.split,losses,opt.deadline)
    for root in roots:rank.suggest(root)
    for root in roots:rank.root(root)
    print('Open leaves',len(rank.unsolved),dict(Counter((p,len(s.walls)) for p,s in rank.unsolved)),
          'rejected',sum(rank.cost[k][0]>=rank.hardest for k in rank.unsolved),flush=True)
    rank.write(opt.out)
if __name__=='__main__':main()
