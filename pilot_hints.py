#!/usr/bin/env python3
"""Rank defenses by testing replies. Print histories usable by strategy_hints.py."""
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
import re, subprocess as sp
from seven_order import play,check
from order_gate import finish_now
from replay import replay

@dataclass(frozen=True)
class Result:
    move:str
    answered:int
    total:int
    lost:bool
    missing:tuple
    follow:tuple
    def hints(self,history):
        yield (*history,self.move)
        for reply,action in self.follow:
            yield (*history,self.move,reply,action)

def run(engine,target,deadline,stock,history,args=()):
    history=tuple(history)
    check(target in (1,2) and 0<=stock<=10 and 3<=deadline<=239 and deadline%2==target%2)
    s=play(history,stock=stock)
    check(s.who!=target-1 and deadline>=len(history)+4)
    replay(7,7,stock,target,history,complete=False)
    text=' '.join(map(str,(target,deadline,stock,*history)))
    p=sp.run([engine,*map(str,args)],input=text+'\n',text=True,check=True,capture_output=True)
    lines=p.stdout.splitlines()
    if finish_now(s):
        tag,move=lines[0].split()
        check(len(lines)==1 and tag=='goal' and move in finish_now(s))
        return [Result(move,0,0,False,(),())],0,0,p.stdout
    legal=dict(s.legal())
    check(lines[0]==f'root {text} candidates {len(legal)}',lines[0])
    order=legal;visits=0;cpu=0
    for j in range(3):
        data=lines[j+1].split()
        check(data[:3]==['round',str(j),'visits'] and data[4]=='cpu')
        check(int(data[3])>=visits and float(data[5])>=cpu)
        visits,cpu=int(data[3]),float(data[5])
        ranking={}
        for row in data[6:]:
            m=re.fullmatch(r'([a-g]\d[hv]?)=(\d+)/(\d+)(!?)',row)
            check(m and m[1] in order and m[1] not in ranking)
            ranking[m[1]]=int(m[2]),int(m[3]),bool(m[4])
        check(ranking)
        order=ranking
    check(len(order)==len(lines)-4)
    result=[]
    for move,row in zip(order,lines[4:]):
        tag,key,count,total,loss,miss,*extra=row.split()
        n,t,lost=order[move]
        check(tag=='candidate' and move==key and miss=='missing' and
              (int(count),int(total),int(loss))==(n,t,int(lost)))
        q=legal[move]
        choices=dict(q.legal())
        allmoves=set(choices)|set(finish_now(q))
        idx=extra.index('suggested')
        missing=extra[:idx]
        check(set(missing)<=allmoves and n+len(missing)==len(allmoves) and len(set(missing))==len(missing))
        check(n<=t<=len(allmoves) and (lost or t==len(allmoves)))
        advice={}
        for pair in extra[idx+1:]:
            a,b=pair.split(':')
            check(a not in missing and a in choices and a not in advice)
            child=choices[a]
            check(b in finish_now(child) or child.apply(b))
            advice[a]=b
        result.append(Result(move,n,t,lost,tuple(missing),tuple(advice.items())))
    return result,visits,cpu,p.stdout

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--engine',type=Path,default=Path('build/pilot'))
    p.add_argument('--runner',type=int,choices=(1,2),default=2)
    p.add_argument('--deadline',type=int,default=38)
    p.add_argument('--stock',type=int,default=10)
    p.add_argument('--rank',type=int,default=1)
    p.add_argument('--log',type=Path)
    p.add_argument('history',nargs='*')
    args=p.parse_args()
    rows,_,_,report=run(args.engine,args.runner,args.deadline,args.stock,args.history)
    if args.log:args.log.write_text(report)
    check(1<=args.rank<=len(rows))
    row=rows[args.rank-1]
    check(not row.lost,'losing move')
    for line in row.hints(args.history):print(*line)
