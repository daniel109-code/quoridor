#!/usr/bin/env python3
"""Convert move suggestions for 7x7 between the two search orientations."""
from pathlib import Path
import argparse
from seven import decode,check
from strategy_hints import encode

def flip_slots(w):
    out=0
    for i in range(6):
        out=(out<<6)|((w>>(6*i))&63)
    return out

def turn(s):
    h,v,key,m=s.split()
    t=int(key)-1
    x=t&127;y=(t>>7)&127;a=(t>>14)&31;b=(t>>19)&31;actor=(t>>24)
    check(x<49 and y<49 and actor in (0,1))
    u=y+7*(6-2*(y//7));w=x+7*(6-2*(x//7))
    dest=1+u+(w<<7)+(b<<14)+(a<<19)+((1-actor)<<24)
    choice=encode(decode(int(m),2),1)
    return f'{flip_slots(int(h,16)):x} {flip_slots(int(v,16)):x} {dest} {choice}'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('paths',nargs='+',type=Path)
    opt=p.parse_args()
    for path in opt.paths:
        with path.open() as f:
            for s in f:
                if not s.strip():continue
                ans=turn(s)
                check(turn(ans)==s.strip())
                print(ans)
