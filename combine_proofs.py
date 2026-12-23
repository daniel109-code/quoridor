#!/usr/bin/env python3
"""Describe how to splice checked Quoridor subgames into a new proof.

This code constructs a certificate. No conclusion follows until the ordinary
checker accepts the resulting proof in its entirety.
"""
from pathlib import Path
from seven_order import Position,check
from strategy_hints import encode

class Assembly:
    def __init__(self,stock,side,win,deadline,line=()):
        check(side in (1,2) and 0<=stock<=10 and (deadline+side)%2==0)
        self.stock=stock
        self.side=side
        self.win=win
        self.deadline=deadline
        ver=7 if line else 6
        words=[f'QP{ver}',7,7,stock,side,self.left(line)]
        if line:words.extend([len(line),*(self.encode(m) for m in line)])
        self.lines=[' '.join(map(str,words))]
        self.used=set()

    def left(self,line):
        return (self.deadline+1)//2-(len(line)+2-self.side)//2

    def encode(self,m):
        return encode(m,self.side)

    def pin(self,key):
        key=str(key)
        check(key and key not in self.used and not any(ch.isspace() for ch in key))
        self.used.add(key)
        return key

    def load(self,refs,reflect=False):
        check(len(refs)>0)
        self.lines.append(('mirror' if reflect else 'load')+' '+str(len(refs)))
        for key,ordinal in refs.items():
            check(isinstance(ordinal,int) and ordinal>=0)
            self.lines.append(f'{ordinal} {self.pin(key)}')

    def node(self,key,line,refs,move=None):
        s=Position(stock=(self.stock,self.stock))
        for act in line:
            s=s.apply(act)
            check(s,line,act)
        a,b=self.side-1,2-self.side
        x,y=(self.encode(s.pawns[p])-128 for p in (a,b))
        d=self.left(line)
        check(0<d<=120)
        turn=int(s.who==a)
        check((turn==int(self.win))==(move is not None))
        r,c=s.stock[a],s.stock[b]
        if not self.win:r,c=c,r
        h,v=[sum(1<<(self.encode(w)&63) for w in s.walls if w[-1]==o) for o in 'hv']
        mask=(1<<36)-1
        check(all(str(x) in self.used for x in refs.values()))
        row=['node',self.pin(key),x,y,turn,d if self.win else -d,r,c,self.encode(move) if move else -1,h,v,mask^h,mask^v,len(refs)]
        for act,child in refs.items():row.extend((self.encode(act),child))
        self.lines.append(' '.join(map(str,row)))

    def write(self,path,root):
        check(str(root) in self.used)
        Path(path).write_text('\n'.join([*self.lines,'root '+str(root)])+'\n')
