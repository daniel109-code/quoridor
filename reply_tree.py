#!/usr/bin/env python3
"""Check an opening strategy assembled from replayable wins or defenses on 7 by 7."""
from dataclasses import dataclass
from collections import Counter,defaultdict
from functools import lru_cache
import argparse,csv,json
from pathlib import Path
from first_reuse import read_transcript
from replay_set import run
from seven_order import check,play,reflected,Position
from replay import replay
from order_gate import finish_now

@lru_cache(maxsize=180000)
def board(path,stock=5):
    if not path:return Position(stock=(stock,stock))
    q=board(path[:-1],stock).apply(path[-1])
    check(q,path)
    return q

def lines(file):
    for line in file.read_text().splitlines():
        if line.strip() and not line.startswith('#'):yield tuple(line.split())

@dataclass(frozen=True)
class Fact:
    duration:int
    file:str
    history:tuple
    record:int
    move:str
    mirror:bool

def legal_audit(q,h,stock=5):
    from seven_order import CELLS,WALLS
    ms=dict(q.legal())
    side=1+q.who
    goals=set(finish_now(q))
    for m in [*CELLS,*WALLS]:
        goal=(len(m)==2 and m[1]==('1' if side==2 else '7'))
        try:replay(7,7,stock,side,[*h,m],complete=goal)
        except ValueError:check(m not in ms and m not in goals,h,m)
        else:check(m in (goals if goal else ms),h,m)
    return ms

class Plan:
    def __init__(self,opt):
        self.opt=opt
        self.side=(1-opt.deadline%2)^int(opt.deny)
        self.stock=opt.stock
        self.sign=-1 if opt.deny else 1
        self.choices=defaultdict(dict)
        self.facts={}
        self.work=0
        self.memo={}
        self.output=[]
        self.gaps={}
        self.stats=Counter()

    def choice(self,h):
        q=board(h[:-1],self.stock);m=h[-1]
        check(q.who==self.side and (m in finish_now(q) or q.apply(m)),h)
        for s,a in [(q,m),(q.flip(),reflected(m))]:
            self.choices[s][a]=max(self.choices[s].get(a,0),len(h)-1)

    def load(self,name):
        folder=Path('recipes',name)
        p=json.loads((folder/'recipe.json').read_text())
        d=p['target']
        check(p.get('stock',5)==self.stock and p['sign']==self.sign and d%2==self.opt.deadline%2 and 1<=d<=180)
        if self.opt.draft:
            path=folder/'matches.log'
            items=read_transcript(path,list(lines(folder/'games.lines')),d,True,sign=self.sign,stock=self.stock)
        else:
            items,n=run(self.opt,folder)
            self.work+=n
        for seq,move,_,j,end in items:
            k=end-len(seq)
            q=board(seq,self.stock)
            check(k>0 and self.sign*(end-d)<=0 and (not move or q.who==self.side))
            for s,m,f in [(q,move,False),(q.flip(),reflected(move) if move else '',True)]:
                if s not in self.facts or self.sign*(self.facts[s].duration-k)>0:
                    self.facts[s]=Fact(k,name,seq,j,m,f)

    def known(self,q,t):
        fact=self.facts.get(q)
        if fact and self.sign*(fact.duration+t-self.opt.deadline)<=0:return fact

    def assess(self,q,t):
        key=(q,t)
        if key in self.memo:return self.memo[key]
        step=self._assess(q,t)
        self.memo[key]=step
        return step

    def _assess(self,q,t):
        if t>=self.opt.deadline:return (0,'limit','') if self.opt.deny else (10**15,'late','')
        goals=finish_now(q)
        if goals:return (0,'goal',goals[0]) if q.who==self.side else (10**15,'lost',goals[0])
        f=self.known(q,t)
        if f:return (0,'proof',f.move)
        if q.who!=self.side:
            costs=[self.assess(s,t+1)[0] for _,s in q.legal()]
            check(costs,q)
            return (sum(costs),'all','')
        steps=[]
        for m,last in self.choices.get(q,{}).items():
            if t>last:continue
            s=q.apply(m)
            check(s,q,m)
            v=self.assess(s,t+1)[0]
            if not v:return (0,'choice',m)
            steps.append((v,'choice',m))
        # A defense against a different opening can give an immediate
        # transposition even if this particular route was never proposed.
        for m,s in q.legal():
            if self.known(s,t+1):return (0,'choice',m)
        if steps:return min(steps)
        return (6**sum(q.stock),'open','')

    def visit(self,h,seen):
        q=board(h,self.stock);t=len(h)
        key=(q,t)
        if key in seen:return
        seen.add(key)
        cost,op,m=self.assess(q,t)
        self.stats[op]+=1
        data=[' '.join(h),op,m,'','','','','']
        if op=='proof':
            f=self.known(q,t)
            data[3:]=[t+f.duration,f.file,f.record,' '.join(f.history),int(f.mirror)]
            check(play(f.history,stock=self.stock)==(q.flip() if f.mirror else q))
        elif op=='limit':
            check(self.opt.deny and t==self.opt.deadline)
        elif op=='goal':
            replay(7,7,self.stock,self.side+1,[*h,m],complete=True)
        elif op=='all':
            pool=legal_audit(q,h,self.stock) if self.opt.audit else dict(q.legal())
            check(pool and not finish_now(q))
            for a in pool:self.visit((*h,a),seen)
        elif op=='choice':
            check(q.who==self.side and q.apply(m))
            if self.opt.audit:replay(7,7,self.stock,self.side+1,[*h,m],complete=False)
            self.visit((*h,m),seen)
        else:
            check(cost>0 and op in ['open','lost','late'])
            self.gaps.setdefault((q.normal(),t),h)
        self.output.append(data)

    def root(self,h):
        q=play(h,stock=self.stock)
        check(len(h)<self.opt.deadline and q==board(h,self.stock) and q.who!=self.side and not finish_now(q),h)
        replay(7,7,self.stock,self.side+1,h,complete=False)
        items=list(q.legal());missing=[]
        check(items)
        for m,s in items:
            if self.assess(s,len(h)+1)[0]:missing.append(m)
        self.visit(h,set())
        print('Start',*h,'covered',len(items)-len(missing),'of',len(items),'gaps',*missing,flush=True)
        return not missing

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    a.add_argument('--verify',type=Path,default=Path('build/verify'))
    a.add_argument('--manifest',type=Path,required=True,help='one recipe name per line, without recipes/')
    a.add_argument('--choices',nargs='*',type=Path,default=[])
    a.add_argument('--start',action='append',required=True)
    a.add_argument('--deadline',type=int,default=63)
    a.add_argument('--deny',action='store_true',help='show the target cannot force a win by the deadline')
    a.add_argument('--stock',type=int,default=5,choices=range(11))
    a.add_argument('--draft',action='store_true',help='use cached answers for planning only')
    a.add_argument('--audit',action='store_true',help='cross-check each expansion with a second implementation')
    a.add_argument('--csv',type=Path)
    a.add_argument('--queue',type=Path)
    opt=a.parse_args()
    check(1<=opt.deadline<=180)
    if opt.draft:print('DRAFT. Search results assumed for planning.')
    p=Plan(opt)
    for (name,) in lines(opt.manifest):p.load(name)
    for f in opt.choices:
        for h in lines(f):p.choice(h)
    done=[p.root(tuple(h.split())) for h in opt.start]
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['position','reason','move','denied_through' if opt.deny else 'win_by','recipe','record','original_line','reflected'])
            w.writerows(p.output)
    if opt.queue:opt.queue.write_text(''.join(' '.join(t)+'\n' for t in p.gaps.values()))
    print('Distinct missing',len(p.gaps),'steps',dict(p.stats))
    if opt.draft or not all(done) or p.gaps:raise SystemExit(3)
    print('ACCEPT P'+str(2-p.side if opt.deny else p.side+1),'cannot force a win by ply' if opt.deny else 'forces a win by ply',opt.deadline,'from every specified start.',p.work,'records checked.')
