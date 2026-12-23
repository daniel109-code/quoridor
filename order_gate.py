#!/usr/bin/env python3
"""Check when a first wall and the following pawn step can exchange order.

The conclusion is a set of sufficient subgames. An open subgame never
counts as a proof. The checker uses only the rules and fixed central replies.
"""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import csv
from pathlib import Path
from seven_order import play,check,Position,audit,WALLS,CELLS,ADJ,edge,blocked,FIXED,NAMES
from replay import replay
from pawnfront import tree,obligations,finish

def finish_now(s):
    """Return all goal moves, including jumps around either side of a pawn."""
    start=CELLS[s.pawns[s.who]]
    target=0 if s.who else 6
    if abs(start[1]-target)>2:return []
    other=CELLS[s.pawns[1-s.who]]
    bars=blocked(s.walls)
    near={t for t in ADJ[start] if edge(t,start) not in bars}
    if other in near:
        near.remove(other)
        jump=(2*other[0]-start[0],2*other[1]-start[1])
        sides={t for t in ADJ[other] if t!=start and edge(t,other) not in bars}
        near.update({jump} if jump in sides else sides)
    return sorted(NAMES[z] for z in near if z[1]==target)

def forward(s):
    check(s.who==1 and s.pawns[1][0]=='d')
    m='d'+str(int(s.pawns[1][1])-1)
    if m==s.pawns[0]:m='d'+str(int(m[1])-1)
    return m if m in CELLS and s.apply(m) else ''

def obligations_by_order(table,pending,instant,verify=False):
    direct={}
    pairs=defaultdict(list)
    cases={}
    count=defaultdict(Counter)
    for k,paths in sorted(pending.items()):
        ply,state=k
        path=paths[0]
        s=play(path)
        check(s.normal()==state and s.who==1)
        check(not finish_now(s))
        if verify:check(not finish(path,2))
        m=forward(s)
        c=count[ply]
        if not m:
            direct[k]=(path,'cannot advance')
            c['blocked']+=1
            continue
        r=s.apply(m)
        line=(*path,m)
        replay(7,7,5,2,line,complete=False)
        if verify:audit(r,line)
        if finish_now(r):
            direct[k]=(path,'P1 can finish')
            c['counterwin']+=1
            continue
        p=[];links=[];goals=0
        for j,q in r.legal():
            finishers=finish_now(q)
            seq=(*line,j)
            if verify:
                replay(7,7,5,2,seq,complete=False)
                if int(q.pawns[1][1])<=3:check(finishers==finish(seq,2),(seq,finishers))
            if finishers:
                goals+=1
                continue
            key=(ply+2,q.normal())
            if j in WALLS:
                p.append((key,seq))
                continue
            # This includes a change of paths that need not be a literal swap.
            # It suffices that an equal-time representative has the same board.
            if key not in table:
                direct[k]=(path,'after '+m+' '+j+' no matching later history')
                c['contact or jump']+=1
                break
            check(key not in instant)
            if verify:check(play(table[key][0]).normal()==q.normal())
            links.append(key)
        if k in direct:continue
        c['can advance']+=1
        c['goals']+=goals
        c['next pawn reused']+=len(links)
        c['next wall obligations']+=len(p)
        for key,seq in p:pairs[key].append(seq)
        cases[k]=(m,links,[v for v,_ in p])
    check(set(direct).isdisjoint(cases) and set(direct)|set(cases)==set(pending))
    return direct,cases,pairs,count

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--audit',action='store_true')
    parser.add_argument('--examples',type=Path)
    opt=parser.parse_args()
    table,edges,todo,terminal=tree(opt.audit)
    pending,instant=obligations(table)
    direct,cases,pairs,count=obligations_by_order(table,pending,instant,opt.audit)
    print('7x7 five each, P2 central response until the first P1 wall, legal positions only')
    print('Distinct first wall positions',len(table),'immediate wins',len(instant),'must check directly',len(direct),'can try to advance',len(cases))
    for ply,c in sorted(count.items()):
        print('Ply',ply,dict(c),'distinct next walls',sum(key[0]==ply+2 for key in pairs))
    print('Total next pawn reuses',sum(c['next pawn reused'] for c in count.values()))
    print('Additional winning moves',sum(c['goals'] for c in count.values()))
    print('Double wall sequences',sum(map(len,pairs.values())),'distinct end positions',len(pairs))
    print('This reduction still requires solving its subgames.')
    if opt.examples:
        with opt.examples.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n'); w.writerow(['ply','first_wall_history','why_direct'])
            for k,(seq,r) in sorted(direct.items()):w.writerow([len(seq),' '.join(seq),r])
if __name__=='__main__':main()
