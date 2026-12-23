#!/usr/bin/env python3
"""Move hints for trying a six-column barrier on 7x7. No answers assumed."""
from itertools import combinations
from argparse import ArgumentParser

def priorities(k,row=0,start=3,max_added=2,side='right',second=False,include_steps=False):
    a=6*row
    left=a+(1 if side=='right' else 0)
    center=left+2
    first=left if side=='right' else left+4
    last=left+4 if side=='right' else left
    pair=(1<<first)|(1<<center)
    candidates=[*range(36),*range(64,100)]
    def emit(H,V,x,w,z,action):
        assert 0<=w<=k and 0<=z<=k
        yield f'{H:x} {V:x} {1+x+(45<<7)+(w<<14)+(z<<19)} {action}'
    for n in range(0,max_added+1):
        for extra in combinations(candidates,n):
            h=sum(1<<j for j in extra if j<64)
            v=sum(1<<(j-64) for j in extra if j>=64)
            if second and n<=1:
                yield from emit(h|1<<center,v,start,k-1,k-1,first)
            if (h|v)&(1<<last):continue
            yield from emit(h|pair,v,start,k-max_added,k-2,last)
            if include_steps and n<max_added:
                for x in (start-1,start+1,start+7):
                    yield from emit(h|pair,v,x,k-max_added+1,k-2,last)

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('stock',type=int)
    p.add_argument('--row',type=int,default=0,choices=range(6))
    p.add_argument('--start',type=int,default=3)
    p.add_argument('--extra',type=int,default=2)
    p.add_argument('--side',choices=('left','right'),default='right')
    p.add_argument('--second',action='store_true')
    p.add_argument('--steps',action='store_true')
    o=p.parse_args()
    for r in priorities(o.stock,o.row,o.start,o.extra,o.side,o.second,o.steps):print(r)
