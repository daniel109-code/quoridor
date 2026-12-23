#!/usr/bin/env python3
"""Track the 7x7 five-wall opening search using already proved continuations.

For scheduling only. This reads evidence from saved check transcripts, some
of which may be partial, and does not issue a root certificate. Only a
checker run on the proof streams is suitable for a new final result.
"""
import argparse, csv
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from time import ctime
from branches import inventory
from seven_order import play,Position,CELLS,WALLS,check,groups
from seven_progress import cases,reflected
from pawnlift import packages,watch
from pawnfront import tree
from order_gate import finish_now,forward
from first_reuse import targets, read_transcript
from replay import replay

def read_all(verifier,refresh):
    for case in cases[:2]:
        for tag in case.runs:
            path=Path(f'results/coverage-7-7-5-{tag}.log')
            if path.exists():yield from watch(path,case.deadline)
    for target in [54,60]:
        for path in sorted(Path('results').glob(f'coverage-7-7-5-{target}.order-*.log')):
            yield from watch(path,target)
    for target,tags in [(54,'b2h-right c4h-d2 c3-c4-d3 e5 c3v-left c3v-right'),
                        (60,'b3-final c4-final c2-final around-c1h a3v-hold-d6h b2h-e5 c2v-hold-c6h c3v-c6h')]:
        for f in tags.split():
            path=Path(f'results/coverage-7-7-5-{target}.{f}.log')
            if path.exists():yield from watch(path,target)
    for branch in inventory:
        n,k,p,end,_=branch.request()
        if (n,k,p)!=(7,5,2) or not branch.win or end>60:continue
        row=branch.row()
        # A log for the entire branch proves the state at its prefix.
        # It does not specify which move, if any, is the winning one.
        yield tuple(branch.line.split()),'',row[-2],row[-3],end
    yield from packages(verifier,refresh)
    keys=targets()
    for path in sorted(Path('results').glob('map-7-7-5-60.map-*.log')):
        yield from read_transcript(path,keys)
    for path in sorted(Path('results').glob('map-7-7-5-60.list-*.log')):
        seq=Path('scratch/'+path.stem[4:]+'.lines')
        keys=[tuple(s.split()) for s in seq.read_text().splitlines()]
        yield from read_transcript(path,keys)
    for path in sorted(Path('results').glob('coverage-7-7-5-60.extend-*.log')):
        yield from watch(path,60)

class Book:
    def __init__(self):
        self.table={}
        self.next={}
        self.cnt=Counter()
    def put(self,s,d,kind,line,reply,ref):
        k=s.normal()
        if k not in self.table or d<self.table[k][0]:
            self.table[k]=(d,kind,line,reply,ref)
            self.cnt[kind]+=1
            return True
        return False
    def add(self,seq,reply,path,idx,target):
        s=play(seq)
        d=target//2-len(seq)//2
        check(d>=1 and s.who==len(seq)%2)
        ref=str(path),idx
        self.put(s,d,'verified',seq,reply,ref)
        if s.who:
            if not reply:return
            s=s.apply(reply)
            seq=(*seq,reply)
            if s is None:
                replay(7,7,5,2,seq)
                return
            d-=1
            self.put(s,d,'after reply',seq,'',ref)
        # Reaching this board is sufficient. The adversary still has
        # exactly the same legal options as in the other history.
        if len(s.walls)>2:return
        check(d>0 and s.who==0)
        if s in self.next and self.next[s][0]<=d:return
        self.next[s]=(d,seq,ref)
    def expand(self):
        for s,(d,seq,ref) in self.next.items():
            check(not finish_now(s))
            for j in (CELLS if len(s.walls)==2 else [*CELLS,*WALLS]):
                q=s.apply(j)
                if q:self.put(q,d,'after P1',(*seq,j),'',ref)
            # Work backwards from a proven P1 turn. Include all P2
            # pawn actions that reach this exact board, even jumps.
            for prev in CELLS:
                if prev[1]=='1' or prev in s.pawns:continue
                a,b=CELLS[prev]
                x,y=CELLS[s.pawns[1]]
                if abs(a-x)+abs(b-y)>2:continue
                p=Position((s.pawns[0],prev),s.stock,1,s.walls)
                if p.apply(s.pawns[1])==s:
                    self.put(p,d+1,'same continuation',seq,s.pawns[1],ref)
            if s.stock[1]<5:
                for m in s.walls:
                    p=Position(s.pawns,(s.stock[0],s.stock[1]+1),1,tuple(i for i in s.walls if i!=m))
                    if p.apply(m)==s:self.put(p,d+1,'same continuation',seq,m,ref)
    def at(self,s,ply):
        check(s.who==ply%2)
        k=s.normal()
        entry=self.table.get(k)
        if entry and entry[0]+ply//2<=30:return entry[1]
        if s.who and ply<60 and finish_now(s):return 'finish'
        return ''
    def attempt(self,s,path,m):
        r=s.apply(m)
        if r is None or finish_now(r):return None
        check(r.who==0 and len(path)%2==1)
        if self.at(r,len(path)+1):return []
        missed=[]
        for j,q in r.legal():
            if not self.at(q,len(path)+2):
                missed.append((j,q))
        return missed

def read_book(verifier,refresh):
    b=Book()
    for item in read_all(verifier,refresh):b.add(*item)
    print('Distinct verified positions after P2 moves',len(b.next),ctime(),flush=True)
    b.expand()
    print('Proved continuations through two walls',len(b.table),dict(b.cnt),ctime(),flush=True)
    return b

def front(b,queue,report,child):
    table,edges,_,_=tree()
    counter=defaultdict(Counter)
    details=[];tasks=defaultdict(list);unknown=defaultdict(list)
    status=Counter()
    for (ply,q),paths in sorted(table.items(),reverse=True):
        path=paths[0]
        s=play(path)
        key=b.at(s,ply)
        m='';pawns=[];walls=[]
        if not key:
            m=forward(s)
            miss=b.attempt(s,path,m) if m else None
            if miss==[]:
                key='joined'
                b.put(s,30-ply//2,'joined',path,m,('direct',0))
            else:
                key='must search' if miss is None else 'open'
                tasks[path[:-1]].append(path[-1])
                for j,r in miss or ():
                    if j in CELLS:
                        pawns.append(j)
                        status[(ply,'pawn')]+=1
                    else:
                        walls.append(j)
                        unknown[(ply+2,r.normal())].append((*path,m,j))
                        status[(ply,'wall')]+=1
        counter[ply][key]+=1
        details.append([ply,' '.join(path),key,m,len(pawns),len(walls),' '.join(pawns),' '.join(walls)])
    for ply,c in sorted(counter.items()):
        n=sum(c.values());openings=c['open']+c['must search']
        print('Ply',ply,'first wall',n-openings,'of',n,'open',openings,dict(c))
        if openings:print('  If central, residual pawn replies',status[(ply,'pawn')],', wall sequences',status[(ply,'wall')],', distinct',sum(k[0]==ply+2 for k in unknown))
    print('First walls still open',sum(map(len,tasks.values())),'of',len(table),flush=True)
    if queue:
        with queue.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('target_ply P1_walls prefix P1_next count'.split())
            for path in sorted(tasks,key=lambda s:(-len(s),s)):
                moves=sorted(tasks[path])
                w.writerow([60,1,' '.join(path),' '.join(moves),len(moves)])
    if report:
        with report.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('ply representative status proposed_step pawn_count wall_count pawn_replies wall_replies'.split())
            w.writerows(sorted(details))
    if child:
        with child.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('target_ply P1_walls prefix P1_next count'.split())
            for ply in sorted({p for p,s in unknown},reverse=True):
                task={s:v for (p,s),v in unknown.items() if p==ply}
                for path,moves in groups(task):
                    w.writerow([60,2,' '.join(path),' '.join(moves),len(moves)])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify',type=Path,default=Path('build/verify'))
    p.add_argument('--refresh',action='store_true')
    for f in ('queue','report','child'):p.add_argument('--'+f,type=Path)
    opt=p.parse_args()
    front(read_book(opt.verify,opt.refresh),opt.queue,opt.report,opt.child)

if __name__=='__main__':main()
