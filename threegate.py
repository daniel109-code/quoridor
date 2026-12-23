#!/usr/bin/env python3
"""Which first walls on turn seven actually require a new set of replies?

This is a conditional reduction. The game positions at the leaves still need
proofs. Use --book for a scheduling estimate from available search receipts.
"""
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
import csv
from seven_order import play,check,Position,audit,WALLS,CELLS,groups
from seven_progress import reflected
from pawnfront import tree
from order_gate import finish_now
from replay import replay

CUT1={'c1h','d1h'}
CUT2={'c2h','d2h'}
CUT3={'c3h','d3h'}
EARLY=CUT1|CUT2|CUT3
START={
 'a1':'c1 d6 b1 d5 a1 d4',
 'b2':'c1 d6 b1 d5 b2 d4',
 'c1':'c1 d6 b1 d5 c1 d4',
 'c3':'c1 d6 c2 d5 c3 d4',
 'd2':'c1 d6 c2 d5 d2 d4',
}

def terminal_check(q,line,verify):
    # q has P1 to play, P2 one step from home and that edge is open.
    # P1 is on rank 3 or below and can't reach rank 7 with one jump.
    # A pawn landing on d1 would have to enter it from c1 and leave
    # precisely the edge over which P2 can jump sideways to c1.
    check(q.who==0 and q.pawns[1]=='d2' and q.pawns[0] in ('a1','b2','c1','c3'))
    check(not (CUT1&set(q.walls)))
    check(not finish_now(q))
    missing=[]
    for move,state in q.legal():
        win=finish_now(state)
        if move in CUT1:
            check(not win)
            missing.append((move,state))
        else:
            check(win,(q,move))
            if verify:replay(7,7,5,2,[*line,move,win[0]])
    return missing

def rearrange(prefix,i,j,k,dst,verify=False):
    # k went down last in i d3 j d2 k. Interchange two or three walls
    # while keeping both pawn moves, stocks and the side to play fixed.
    results=[]
    for v,z in ((i,j),(j,i)):
        for h1,h2 in ((k,v),(v,k)):
            branch=(*prefix,h1,'d3',h2,'d2')
            s=play(prefix)
            for x in branch[len(prefix):]:
                s=s.apply(x)
                if s is None:break
            if s is None:continue
            if s.apply(z)!=dst:continue
            if verify:replay(7,7,5,2,[*branch,z],complete=False)
            results.append((s,branch,z))
    check(results,(prefix,i,j,k))
    return results

def reduce_cases(book=None,audit_all=False,exhaustive=False):
    roots=tree()[0]
    totals=Counter()
    outstanding={}
    for p,seq in START.items():
        path=tuple(seq.split())
        start=play(path)
        check(start.pawns==(p,'d4') and not start.walls and start.who==0)
        if audit_all:audit(start,path)
        seen=set();unproved=defaultdict(list)
        count=Counter();triples=set();pairs=set();contacts=set();forced=set()
        cands=defaultdict(set)
        outright=[]
        def ask(q,line,key):
            unproved[(len(line),q.normal())].append(line)
            count[key]+=1
        for i,s in start.legal():
            if i not in WALLS or s.normal() in seen:continue
            seen.add(s.normal())
            count['first']+=1
            if book and book.at(s,7):
                count['proven']+=1;continue
            line=(*path,i)
            if i in EARLY:
                if not book or i in CUT3:
                    count['critical first']+=1
                    outright.append(line)
                    continue
            t=s.apply('d3')
            check(t is not None and not finish_now(t))
            if audit_all:audit(t,(*line,'d3'))
            for j,q in t.legal():
                seq=(*line,'d3',j)
                if finish_now(q):
                    count['goal']+=1;continue
                if book and book.at(q,9):
                    count['proven child']+=1;continue
                if j not in WALLS:
                    if (9,q.normal()) in roots and not book:
                        count['later first']+=1
                    else:
                        contacts.add(q.normal())
                        ask(q,seq,'pawn')
                    continue
                if {i,j}&(CUT1|CUT2):
                    pairs.add(q.normal())
                    ask(q,seq,'pair')
                    continue
                # Both intervening walls leave the next step open. For
                # P1 at d2 the jump to d1 was already a goal.
                check(p!='d2')
                alt=(*seq,'d2')
                dst=q.apply('d2')
                check(dst and dst.pawns==(p,'d2') and not finish_now(dst))
                if exhaustive:
                    blockers=terminal_check(dst,alt,audit_all)
                else:
                    blockers=[(k,dst.apply(k)) for k in sorted(CUT1) if dst.apply(k)]
                    check(not set(dst.walls)&CUT1)
                count['quiet pair']+=1
                for k,final in blockers:
                    count['third cut']+=1
                    triples.add(final.normal())
                    reorder=rearrange(path,i,j,k,final,audit_all)
                    if book and any(book.at(parent,10) for parent,seq2,act in reorder):
                        count['covered triple']+=1
                    else:
                        for parent,seq2,act in reorder:cands[parent.normal()].add(final.normal())
                        if book:ask(final,(*alt,k),'triple')
        full=set().union(*cands.values()) if cands else set()
        while full:
            k=max(cands,key=lambda x:len(full&cands[x]))
            check(cands[k]&full)
            full-=cands[k]
            forced.add(k)
        count['forced set']=len(forced)
        count['unique pairs']=len(pairs)
        count['unique contacts']=len(contacts)
        count['unique triples']=len(triples)
        count['unproved triples']=sum(1 for ply,q in unproved if ply==11)
        for line in outright:unproved[(7,play(line).normal())].append(line)
        print(p,dict(count),flush=True)
        totals.update(count)
        for key,paths in unproved.items():outstanding.setdefault(key,[]).extend(paths)
    print('Totals',dict(totals))
    print('Direct obligations by ply',dict(Counter(p for p,q in outstanding)))
    print('The forced set counts sufficient P1 turns after d2, chosen greedily. They can replace the individual third-cut checks.')
    print('This is a reduction. Remaining obligations, including any forced d2 replies used, still require proofs.')
    return outstanding

def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument('--book',action='store_true')
    p.add_argument('--audit',action='store_true')
    p.add_argument('--exhaustive',action='store_true')
    p.add_argument('--queue',type=Path)
    opt=p.parse_args()
    b=None
    if opt.book:
        from opening_book import read_book
        b=read_book(Path('build/verify'),False)
    buckets=reduce_cases(b,opt.audit,opt.exhaustive)
    if opt.queue:
        with opt.queue.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('target_ply P1_walls prefix P1_next count'.split())
            for ply in (11,9,7):
                for stock in (3,2,1):
                    work={q:paths for (t,q),paths in buckets.items() if t==ply and len(q.walls)==stock}
                    for path,moves in groups(work):
                        w.writerow([60,stock,' '.join(path),' '.join(moves),len(moves)])
if __name__=='__main__':main()
