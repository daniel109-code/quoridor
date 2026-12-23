#!/usr/bin/env python3
"""Compute which early lines are still needed by the central P2 strategy.

Scheduling only. Each matching checker receipt identifies the proof to replay.
An absent record gives an open subgame, regardless of earlier search verdicts.
"""
import argparse, csv
from collections import Counter,defaultdict
from pathlib import Path
from seven_order import Position,play,check,WALLS,CELLS,groups,audit
from opening_book import read_book
from indexed_claims import Catalog
from order_gate import finish_now,forward
from replay import replay

def late(book,table):
    count=0
    for row in csv.DictReader(open(table)):
        seq=tuple(row['prefix'].split())
        check(len(seq) in (9,11))
        if not row['proof'].startswith('exchange'):continue
        s=play(seq)
        check(row['P2']=='d2' and s.pawns[1]=='d3')
        book.add(seq,'d2',table,count,60)
        count+=1
    print('Exchange rows from the four-turn plan',count,flush=True)

class Tree:
    def __init__(self,book,cat,after=6,expand=1,auditor=False):
        self.book=book
        self.cat=cat
        self.after=after
        self.limit=expand
        self.audit=auditor
        self.memo={}
        self.gaps=defaultdict(list)
        self.count=defaultdict(Counter)
        self.open=Counter()
        self.references=Counter()
        self.locations=defaultdict(list)
        self.catalog=Counter()
    def leaf(self,s,line):
        ply=len(line)
        key=s.normal()
        ref=self.book.table.get(key)
        if ref and ref[0]+ply//2<=30:
            d,kind,old,move,src=ref
            self.references[str(src[0])]+=1
            self.locations[(ply,key)].append((kind,d,old,move,src))
            return kind
        if self.cat:
            got=self.cat.best(s,30-ply//2)
            if got:
                claim,d,move,src,flip=got
                if s.who and move:
                    replay(7,7,5,2,[*line,move],complete=move in finish_now(s))
                self.references['index '+str(src)]+=1
                self.locations[(ply,key)].append(('index',d,line,move,(src,claim)))
                self.catalog[ply]+=1
                return 'index'
        # If the last P1 move placed a wall, try every permutation that
        # makes one of the walls the last move. Require the exact P1 parent
        # to have a checked win for P2 with sufficient time remaining.
        if s.who and s.stock[0]<5 and s.stock[1]==5:
            for j in s.walls:
                p=Position(s.pawns,(s.stock[0]+1,s.stock[1]),0,tuple(w for w in s.walls if w!=j))
                ref=self.book.table.get(p.normal())
                if ref and ref[0]+ply//2<=30:
                    check(p.apply(j)==s)
                    d,kind,old,move,src=ref
                    self.references[str(src[0])]+=1
                    self.locations[(ply,key)].append(('permute '+j,d,old,move,src))
                    return 'permute'
        return ''
    def visit(self,s,line):
        ply=len(line)
        key=ply,s.normal()
        if key in self.memo:
            if key in self.gaps:self.gaps[key].append(line)
            return self.memo[key]
        check(s.who==ply%2 and s.stock[1]==5 and ply<=11,line,s)
        if self.audit:
            check(play(line)==s)
            replay(7,7,5,2,line,complete=False)
        wins=finish_now(s)
        if wins:
            check(s.who==1,line)
            if self.audit:replay(7,7,5,2,[*line,wins[0]])
            verdict='goal'
            ok=True
        elif (verdict:=self.leaf(s,line)):
            ok=True
        elif not s.who:
            check(ply<11)
            if self.audit:audit(s,line)
            ok=True
            for j,p in s.legal():
                if j in WALLS and ply<self.after:continue
                ok=self.visit(p,(*line,j)) and ok
            verdict='all replies'
        else:
            step=forward(s)
            # If we are two steps from home, a further step is cheap
            # to test. Otherwise stop at the requested number of walls.
            if (not step or ply>=11 or finish_now(s.apply(step)) or
                (step=='d2' and ply>=9 and set(s.walls)&{'c1h','d1h'}) or
                (len(s.walls)>self.limit and not (ply==9 and s.pawns[1]=='d3' and len(s.walls)==2))):
                verdict='unresolved'
                self.gaps[key].append(line)
                ok=False
            else:
                verdict='central'
                ok=self.visit(s.apply(step),(*line,step))
        self.count[ply][verdict]+=1
        if not ok:self.open[ply]+=1
        self.memo[key]=ok
        return ok
    def report(self,queue=None,refs=None):
        status=self.visit(Position(),())
        for ply,counts in sorted(self.count.items()):
            total=sum(counts.values())
            print(ply,'settled',total-self.open[ply],'of',total,'remaining',self.open[ply],dict(counts))
        print('Missing leaves by ply, walls',dict(Counter((ply,len(key.walls)) for ply,key in self.gaps)))
        print('Catalog hits by ply',dict(self.catalog))
        print('Distinct support files',len(self.references),'unresolved',len(self.gaps),flush=True)
        if queue:
            with Path(queue).open('w') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow('target_ply P1_walls prefix P1_next count'.split())
                for ply,stock in sorted({(p,len(k.walls)) for p,k in self.gaps},reverse=True):
                    work={k:v for (p,k),v in self.gaps.items() if p==ply and len(k.walls)==stock}
                    for path,moves in groups(work):
                        w.writerow([60,stock,' '.join(path),' '.join(moves),len(moves)])
        if refs:
            with Path(refs).open('w') as f:
                w=csv.writer(f,lineterminator='\n');w.writerow('ply kind depth reference reply source record'.split())
                for (ply,q),rows in sorted(self.locations.items()):
                    for kind,d,origin,m,(src,num) in rows:w.writerow([ply,kind,d,' '.join(origin),m,src,num])
        check(status==(not self.gaps))
        print('A complete scheduling table would still require rechecking its supporting proofs.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify',type=Path,default=Path('build/verify'))
    p.add_argument('--catalog',type=Path,nargs='+')
    p.add_argument('--extensions',type=Path,nargs='+')
    p.add_argument('--after',type=int,nargs='+',default=[6])
    p.add_argument('--expand',type=int,default=1)
    p.add_argument('--files')
    p.add_argument('--audit',action='store_true')
    opt=p.parse_args()
    book=read_book(opt.verify,False)
    late(book,Path('four7.csv'))
    if opt.extensions:
        from extensions import request_lines,add_parents
        lines=set(line for file in opt.extensions for line in request_lines(file))
        done=sum(not missing for line,n,missing,hit in add_parents(book,lines,opt.audit))
        print('Extended',done,'of',len(lines),'positions',flush=True)
    cat=None
    if opt.catalog:
        cat=Catalog()
        for f in opt.catalog:cat.read(f,f.name)
    for after in opt.after:
        print('Only pawn moves through ply',after,flush=True)
        graph=Tree(book,cat,after,opt.expand,opt.audit)
        out=opt.files
        graph.report(out and f'{out}-{after}.csv',out and f'{out}-{after}-refs.csv')
if __name__=='__main__':main()
