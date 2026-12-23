#!/usr/bin/env python3
"""Tabulate checked subgames without promoting an unfinished proof to a whole-game result."""
from argparse import ArgumentParser
from collections import Counter
import csv
from dataclasses import dataclass
from pathlib import Path
import re
from branches import inventory
from seven import decode,check
from replay import replay

@dataclass(frozen=True)
class Case:
    stock: int
    player: int
    deadline: int
    prefix: str
    runs: tuple
    # All parts here have P1 making the next move and P2 responding.
    def moves(self):
        for i in [*range(36), *range(64,100), *range(128,177)]:
            name=decode(i,self.player)
            try:replay(7,7,self.stock,2,[*self.prefix.split(),name],complete=False)
            except ValueError:continue
            yield i,name

cases=[
    Case(5,2,54,'d2 d6 d3 d5',('54.four','54.fifth')),
    Case(5,2,60,'',('60.warm15-a1h','60.vertical','60.try')),
    Case(10,1,33,'',('33.fold','33.reverse','33.race','33.quickfold')),
]

def reflected(name):
    if not name:return name
    right=ord('g') if len(name)==2 else ord('f')
    return chr(right-(ord(name[0])-ord('a')))+name[1:]

def collect(case):
    n,k,p,t,line=7,case.stock,case.player,case.deadline,case.prefix
    x=line.split()
    check(all(reflected(m)==m for m in x))
    mapped=dict(case.moves())
    choices={}
    def add(name,reply,ref,count,bound):
        check(name in mapped.values(),name)
        if reply:replay(n,n,k,2,x+[name,reply],complete=False)
        old=choices.get(name)
        if not old or (bound if p==2 else -bound,not reply)<(old[3] if p==2 else -old[3],not old[0]):
            choices[name]=(reply,ref,count,bound)
    for src in case.runs:
        file=Path('results',f'coverage-7-7-{k}-{src}.log')
        if not file.exists():continue
        statements=file.read_text().split('\n')[:-1]
        if not statements:continue
        head=statements[0]
        d=(t+1)//2-len(x)//2
        encoded=''.join(str(next(i for i in range(128,177) if decode(i,p)==q))+',' for q in x)
        check(head==f'AUDIT 7x7 stock={k} target=P{p} turns={d} sign={1 if p==2 else -1} total={len(mapped)} prefix={encoded}',head)
        local=set()
        records=0
        for statement in statements[1:]:
            # A stopped stream can end halfway through its next record.
            # Only earlier complete, individually checked COVER events count.
            tail=re.fullmatch(r'REJECT claim (\d+): truncated binary record',statement)
            if tail:
                check(statement==statements[-1] and int(tail[1])>records,statement)
                break
            if statement.startswith('COVERED '):
                check(statement.startswith(f'COVERED {len(local)}/{len(mapped)} missing='),statement)
                continue
            match=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',statement)
            check(match,statement)
            act,idx,left,reply=map(int,match.groups())
            check(idx>=records and idx>0 and act in mapped and act not in local and left==len(mapped)-len(local)-1)
            local.add(act)
            records=idx
            add(mapped[act],decode(reply,p) if reply>=0 else '',str(file),idx,t)
    for branch in inventory:
        width,stock,side,end,_=branch.request()
        if (width,stock,side)!=(n,k,p) or branch.win!=(p==2):continue
        if end>t if p==2 else end<t:continue
        seq=branch.line.split()
        if seq[:len(x)]!=x:continue
        suffix=seq[len(x):]
        if len(suffix)==1 and branch.reply:choice=suffix[0];reply=branch.reply
        elif len(suffix)==2 and not branch.reply:choice,reply=suffix
        else:continue
        row=branch.row()
        add(choice,reply,row[-2],row[-3],end)
    result=[]
    for move in sorted(mapped.values()):
        other=reflected(move)
        match=choices.get(move);status='checked'
        if other in choices and (not match or (choices[other][3]<match[3] if p==2 else choices[other][3]>match[3])):
            r,f,q,h=choices[other]
            match=(reflected(r),f,q,h)
            status='reflection of '+other
        if not match:
            reply=ref=count=bound=''
            status='open'
        else:
            reply,ref,count,bound=match
            if reply:replay(n,n,k,2,[*x,move,reply],complete=False)
        result.append((k,line,('P2 wins by' if p==2 else 'P1 denied through'),t,move,status,reply,bound,ref,count))
    closed=[r for r in result if r[5]!='open']
    print(f'{k} walls each, {line or "initial board"}, {result[0][2]} {t}. Covered {len(closed)}/{len(mapped)}, including {sum(r[5]!="checked" for r in closed)} via reflection.')
    print('Replies',dict(Counter(r[6] for r in closed).most_common()))
    print('Open',' '.join(r[4] for r in result if r[5]=='open') or 'none')
    return result

if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--csv',type=Path)
    opt=args.parse_args()
    rows=[row for case in cases for row in collect(case)]
    if opt.csv:
        with opt.csv.open('w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow('walls_each prefix claim target_ply P1_choice status P2_reply checked_ply checker_transcript claim_number'.split())
            writer.writerows(rows)
