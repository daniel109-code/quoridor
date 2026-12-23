#!/usr/bin/env python3
"""Check a strategy on 7×7 that advances down the central file until P1 spends a wall."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import csv
import re
import subprocess as sp
from seven import decode
from pathlib import Path
from seven_order import Position, play, CELLS, WALLS, audit, check
from seven_progress import reflected
from replay import replay
from doublewalls import validate


def finish(seq,who):
    answers=[]
    for f in 'abcdefg':
        square=f+('1' if who==2 else '7')
        try:replay(7,7,5,who,[*seq,square])
        except ValueError:continue
        answers.append(square)
    return answers


def tree(crosscheck=False):
    """Match positions only at equal times. All P1 pawn options remain available."""
    layer={():1}
    choices=defaultdict(list)
    terminal=Counter()
    todo=Counter()
    edges=[]
    for i in range(7):
        if not layer:break
        later=Counter()
        for path,multiplicity in layer.items():
            state=play(path)
            check(state==state.normal() and not state.walls and state.who==0)
            check(not finish(path,1),path)
            if crosscheck:audit(state,path)
            for act,child in state.legal():
                seq=(*path,act)
                if act in WALLS:
                    choices[(len(seq),child.normal())].append(seq)
                    todo[len(seq)]+=multiplicity
                    continue
                wins=finish(seq,2)
                if wins:
                    terminal[len(seq)+1]+=multiplicity
                    edges.append((path,act,wins[0],True,multiplicity))
                    continue
                reply='d'+str(int(child.pawns[1][1])-1)
                if reply==child.pawns[0]:reply='d'+str(int(reply[1])-1)
                dest=child.apply(reply)
                check(dest is not None,seq)
                seq=(*seq,reply)
                replay(7,7,5,2,seq,complete=False)
                if dest!=dest.normal():seq=tuple(map(reflected,seq))
                check(play(seq)==dest.normal())
                edges.append((path,act,reply,False,multiplicity))
                later[seq]+=multiplicity
        # The policies here use only equal sequences of moves in the future.
        # Histories with matching pawns, supplies, turn and time can share them.
        representative={}
        for seq in sorted(later):representative.setdefault(play(seq),seq)
        layer=Counter()
        for seq,k in later.items():layer[representative[play(seq)]]+=k
    check(not layer,layer)
    return choices,edges,todo,terminal


def obligations(table):
    instant={}
    pending={}
    for key,paths in table.items():
        reached=play(paths[0])
        check((len(paths[0]),reached.normal())==key)
        if int(reached.pawns[1][1])<=3:
            successes=finish(paths[0],2)
            if successes:
                instant[key]=(reached,successes[0])
                continue
        pending[key]=paths
    return pending,instant


def verified_branch(data,verifier,target):
    # This file proves the full game from a named P2 response, including
    # every following P1 move. Do not rely on the solver's label or log.
    with sp.Popen(['zstd','-qdc',data],stdout=sp.PIPE) as unzip:
        result=sp.run([verifier],stdin=unzip.stdout,capture_output=True)
        unzip.stdout.close()
        check(unzip.wait()==0 and result.returncode==0,data,result.stderr[-140:])
    m=re.fullmatch(r'ACCEPT_BRANCH 7x7 stock=5 target=P2 turns_left=(\d+) WIN records=(\d+) line=([\d,]+)\n',result.stdout.decode())
    check(m,data,result.stdout)
    line=tuple(decode(int(t),2) for t in m[3].split(','))
    check(len(line)%2==0 and len(line)>=2 and len(line)+2*int(m[1])<=target)
    check(int(m[1])>0 and int(m[2])>0 and line[-2] in WALLS)
    replay(7,7,5,2,line,complete=False)
    state=play(line[:-1])
    check(state.who==1 and state.apply(line[-1])==play(line))
    return {line[-2]:(state,line[:-1],line[-1],int(m[2]))},int(m[2])


def exchange(pending,proofs,barred,verify):
    """Fill an uncovered first wall only with goals and direct cut proofs."""
    from lasttwo import swaps,PRE
    count,finishes,reused=0,0,0
    for p in PRE:
        line=tuple(PRE[p].split())
        start=play(line)
        if not any((9,s.normal()) in pending and (9,s.normal()) not in proofs
                   for i,s in start.legal() if i in WALLS):continue
        origin,critical,out=swaps(p,verify)
        check(line==origin)
        for i in sorted(WALLS.keys()-critical):
            actual=start.apply(i)
            key=(9,actual.normal())
            if key not in pending or key in proofs:continue
            children=[(j,r) for (a,j),r in out.items() if a==i]
            check(children)
            cuts=[j for j,r in children if r=='swap']
            demands=[(9,start.apply(j).normal()) for j in cuts]
            if not all(j in barred for j in demands):continue
            # A step to d2 is fixed by left-right reflection. After a later
            # cut j the pre-checked order j, d2, i has the identical state.
            proofs[key]=(actual,'d2','exchange '+','.join(sorted(cuts)),'',(*origin,i))
            count+=1
            finishes+=len(children)-len(cuts)
            reused+=len(cuts)
    print('Wall-order reduction',count,'extra positions,',finishes,'immediate wins and',reused,'exchanges')


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--audit',action='store_true')
    parser.add_argument('--verify',type=Path,default=Path('build/verify'))
    parser.add_argument('--ply',type=int,choices=(54,60),default=60)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--after',type=int,choices=(0,2,4,6,8,10),default=0,help='P1 uses only pawn moves through this ply')
    parser.add_argument('--branch',action='append',type=Path,default=[],help='additional full proof after a P2 reply')
    parser.add_argument('--prior-54',action='append',type=Path,default=[],help='additional partial proof at ply 54')
    parser.add_argument('--edges',type=Path)
    parser.add_argument('--exchange',action='store_true',help='allow a late wall exchange after checking its premises')
    parser.add_argument('--queue',type=Path)
    parser.add_argument('--plan',type=Path)
    parser.add_argument('--enumerate',action='store_true',help='only enumerate, do not read proofs')
    opt=parser.parse_args()
    table,edges,todo,terminal=tree(opt.audit)
    if opt.after:
        print('Restriction on P1. Only pawn moves through ply',opt.after)
        table={k:paths for k,paths in table.items() if k[0]>opt.after}
        todo=Counter({t:n for t,n in todo.items() if t>opt.after})
    pending,instant=obligations(table)
    print('Before the first wall',len({e[0] for e in edges}),'P1 positions up to reflection and',len(edges),'pawn decisions')
    print('Histories with only pawn moves',sum(terminal.values()),'P2 wins by ply',max(terminal),dict(sorted(terminal.items())))
    print('Histories ending at the first wall',sum(todo.values()),'grouped by ply',dict(sorted(todo.items())))
    print('Distinct positions at the first wall',len(table),'immediate P2 wins',len(instant),'other cases',len(pending))
    if opt.edges:
        with opt.edges.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['representative','P1','P2','finish','histories'])
            for path,act,reply,won,q in edges:w.writerow([' '.join(path),act,reply,int(won),q])
    proofs={}
    barred=set()
    if not opt.enumerate:
        folder=opt.folder or Path(f'certificates/first-{opt.ply}')
        files=[(f,opt.ply) for f in sorted(folder.glob('*.qb.zst'))]
        files+=[(f,54) for f in opt.prior_54]
        files+=[(f,0) for f in opt.branch]
        for file,deadline in files:
            if deadline:local,n=validate(file,opt.verify,deadline,free_path=True)
            else:local,n=verified_branch(file,opt.verify,opt.ply)
            count=0
            for state,path,reply,r in local.values():
                k=(len(path),state.normal())
                if k in pending and reply=='d2' and k[0]==9:barred.add(k)
                if k not in pending or k in proofs:continue
                proofs[k]=(state,reply,file.name,r,path)
                count+=1
            print(file.name,'checked',n,'claims, additional cases',count,flush=True)
    if opt.exchange and opt.after<=8:
        exchange(pending,proofs,barred,opt.audit)
    bystep=Counter(t for t,s in table)
    missing=defaultdict(list)
    for k,paths in pending.items():
        if k not in proofs:missing[paths[0][:-1]].append(paths[0][-1])
    for depth,n in sorted(bystep.items()):
        left=sum(len(v) for seq,v in missing.items() if len(seq)==depth-1)
        print('Ply',depth,'covered',n-left,'of',n,'open',left)
    if opt.queue:
        with opt.queue.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('target_ply P1_walls prefix P1_next count'.split())
            for path in sorted(missing,key=lambda p:(-len(p),p)):
                moves=sorted(missing[path])
                w.writerow([opt.ply,1,' '.join(path),' '.join(moves),len(moves)])
    if opt.plan:
        with opt.plan.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('prefix P2 proof record'.split())
            for key,paths in table.items():
                if key in proofs:state,reply,file,ref,_=proofs[key]
                elif key in instant:
                    state,reply=instant[key];file='goal';ref=''
                else:continue
                for path in paths:
                    actual=play(path)
                    check(actual==state or actual==state.flip())
                    action=reply if state==actual else reflected(reply)
                    if action:replay(7,7,5,2,[*path,action],complete=len(action)==2 and action[1]=='1')
                    w.writerow([' '.join(path),action,file,ref])
    if missing:
        print('Incomplete opening plan.',sum(len(v) for v in missing.values()),'distinct first-wall positions still need proof.')
        if not opt.enumerate:raise SystemExit(3)
    else:
        check(len(proofs)+len(instant)==len(table))
        print('Complete. P2 wins by ply',opt.ply,'if P1 uses only pawn moves through ply',opt.after)

if __name__=='__main__':main()
