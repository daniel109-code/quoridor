#!/usr/bin/env python3
"""Check conditional P2 wins against two consecutive P1 wall turns on 7 by 7."""
from argparse import ArgumentParser
from collections import defaultdict, Counter
import csv
from pathlib import Path
import re
import subprocess as sp
from seven import decode, check
from seven_progress import reflected
from seven_order import WALLS, play, audit, groups
from replay import replay

# These replies form part of the mathematical statement. They can be
# tested from the very beginning without loading any solver logs.
def plan(target,left=False):
    if target==54:
        replies={'c2h':'e5','c4h':'e5','d2h':'c5','d4h':'c5','d4':'d3'}
        if left:replies.update(c3v='c5',d3v='e5')
        return ('d2','d6','d3','d5'), 'd4', replies
    if target==60:
        return (), 'd6', {'c6h':'e7','d6h':'c7'}
    raise ValueError(target)

def histories(target,count=2,crosscheck=True,left=False):
    base,default,replies=plan(target,left)
    result=defaultdict(list)
    s=play(base)
    if crosscheck:audit(s,base)
    for i,after in s.legal():
        if count==2 and i not in WALLS:continue
        r=replies.get(i,default)
        pos=after.apply(r)
        path=(*base,i,r)
        check(pos is not None and pos.who==0,path)
        if crosscheck:
            replay(7,7,5,2,path,complete=False)
            audit(pos,path)
        for j,t in pos.legal():
            if count!=None and int(i in WALLS)+int(j in WALLS)!=count:continue
            check(t.who==1)
            result[t.normal()].append((*path,j))
    n=sum(map(len,result.values()))
    if count==2:check(n==4920,n)
    return dict(result)

def parse(target,audit_lines,records,*,free_path=False):
    audit_lines=audit_lines.splitlines()
    check(len(audit_lines)>=2)
    m=re.fullmatch(r'AUDIT 7x7 stock=5 target=P2 turns=(\d+) sign=1 total=(\d+) prefix=([\d,]*)',audit_lines[0])
    check(m,audit_lines[0])
    path=tuple(decode(int(t),2) for t in m[3].strip(',').split(',') if t)
    check(len(path)%2==0 and 2*int(m[1])+len(path)==target,path)
    if not free_path:
        base=plan(target)[0]
        check(len(path)==len(base)+2 and path[:-2]==base,path)
    total=int(m[2])
    replay(7,7,5,2,path,complete=False)
    legal=dict(play(path).legal())
    check(len(legal)==total)
    local={}
    prev=0
    for line in audit_lines[1:-1]:
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',line)
        check(m,line)
        j=decode(int(m[1]),2)
        record=int(m[2])
        check(prev<=record<=records and record>0)
        prev=record
        reply=decode(int(m[4]),2) if int(m[4])>=0 else ''
        check(j in legal and j not in local and int(m[3])==len(legal)-1-len(local))
        if reply:replay(7,7,5,2,[*path,j,reply],complete=len(reply)==2 and reply[1]=='1')
        local[j]=(legal[j],(*path,j),reply,record)
    m=re.fullmatch(fr'COVERED {len(local)}/{len(legal)} missing=([\d,]*)',audit_lines[-1])
    check(m,audit_lines[-1])
    remaining={decode(int(t),2) for t in m[1].split(',') if t}
    check(remaining==legal.keys()-local.keys())
    return local

def validate(data,verifier,target,*,free_path=False):
    # Only use coverage output produced by this invocation of verify.
    # No earlier log or search result supplies a premise.
    with sp.Popen(['zstd','-qdc',data],stdout=sp.PIPE) as unzip:
        result=sp.run([verifier,'--watch-win'],stdin=unzip.stdout,capture_output=True)
        unzip.stdout.close()
        check(unzip.wait()==0,data)
    verdict=re.fullmatch(rb'INCOMPLETE records=([0-9]+)\n',result.stdout)
    check(result.returncode==3 and verdict,data,result.stdout,result.stderr[-140:])
    records=int(verdict[1])
    return parse(target,result.stderr.decode(),records,free_path=free_path),records

def join(table,solved,arrivals):
    """Derive a reply only when the exact position *after* that reply agrees.

    All input receipts here use the same fixed deadline, path length and
    player to move.  A second independent replay checks the replacement.
    """
    count=0
    for k,paths in table.items():
        if k in solved:continue
        path=paths[0]
        start=play(path)
        check(start.who==1 and start.normal()==k)
        for move,pos in start.legal():
            ref=arrivals.get(pos.normal())
            if not ref:continue
            basis,old,record,file=ref
            old_end=play((*basis,old))
            check(len(basis)==len(path) and old_end.who==pos.who==0)
            check(old_end==pos or old_end.flip()==pos)
            replay(7,7,5,2,[*path,move],complete=False)
            solved[k]=(start,basis,move,record,file,old)
            count+=1
            break
    return count

def scan(folder,verifier,target,table,verbose=True):
    solved={};arrivals={}
    total=0
    for f in sorted(folder.glob('*.qb.zst')):
        proofs,n=validate(f,verifier,target)
        total+=n
        add=0
        for position,proofpath,reply,record in proofs.values():
            k=position.normal()
            if reply:
                dst=position.apply(reply)
                if dst is not None:
                    check(dst.who==0)
                    arrivals.setdefault(dst.normal(),(proofpath,reply,record,f.name))
            if k not in table or k in solved:continue
            solved[k]=(position,proofpath,reply,record,f.name,reply)
            add+=1
        if verbose:print(f.name,n,'verified claims. New positions',add,'cumulative',len(solved),flush=True)
    extra=join(table,solved,arrivals)
    if verbose:print('Additional positions with identical continuations after the P2 reply',extra)
    return solved,total

def queue(target,table,solved):
    task={k:v for k,v in table.items() if k not in solved}
    result=groups(task)
    check(sum(len(ms) for _,ms in result)==len(task))
    return result

def rows(target,table,solved):
    for k in sorted(table):
        if k not in solved:continue
        state,basis,reply,record,file,old=solved[k]
        for path in sorted(table[k]):
            pos=play(path)
            check(pos==state or pos==state.flip())
            mirror=pos!=state
            action=reflected(reply) if mirror else reply
            reference=play(basis)
            check(len(path)==len(basis))
            if action:replay(7,7,5,2,[*path,action],complete=False)
            changed=reference.normal()!=k
            if changed:
                check(action and old)
                end=pos.apply(action)
                checked=reference.apply(old)
                check(end is not None and checked is not None and end.normal()==checked.normal())
                mirror=end!=checked
            yield [target,' '.join(path),action,file,record,' '.join(basis),int(mirror),old,int(changed)]

def main():
    a=ArgumentParser(description=__doc__)
    a.add_argument('ply',type=int,choices=(54,60))
    a.add_argument('--folder',type=Path)
    a.add_argument('--verify',type=Path,default=Path('build/verify'))
    a.add_argument('--csv',type=Path)
    a.add_argument('--remaining',type=Path)
    a.add_argument('--left',action='store_true',help='answer c3v with c5 at ply 6 and mirror this choice')
    opt=a.parse_args()
    t=opt.ply
    folder=opt.folder or Path(f'certificates/pairs-{t}')
    check(not opt.left or t==54)
    table=histories(t,left=opt.left)
    count=sum(map(len,table.values()))
    print('7x7 five each, prefix', ' '.join(plan(t)[0]) or 'empty','P1 walls twice, P2 by',t)
    print(count,'legal histories.',len(table),'distinct positions up to reflection.')
    solved,total=scan(folder,opt.verify,t,table)
    out=list(rows(t,table,solved))
    if opt.csv:
        with opt.csv.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('target_ply moves P2_response proof_file record checked_history reflected original_reply join_after_reply'.split())
            w.writerows(out)
    missing=queue(t,table,solved)
    if opt.remaining:
        with opt.remaining.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('target_ply P1_walls prefix P1_next count'.split())
            for path,actions in missing:
                w.writerow([t,2,' '.join(path),' '.join(actions),len(actions)])
    print(len(out),'of',count,'histories.',len(solved),'of',len(table),'positions.',total,'verified claims.')
    if missing:
        print('INCOMPLETE',len(table)-len(solved),'open positions')
        return 3
    check(len(out)==count and len(solved)==len(table))
    print('ACCEPT_PAIRS 7x7 stock=5 target=P2 by_ply='+str(t),'P1_walls_twice')
    return 0
if __name__=='__main__':raise SystemExit(main())
