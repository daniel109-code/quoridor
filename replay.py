#!/usr/bin/env python3
"""Check legality, inventories, notation, winner and length of saved optimal lines."""
from argparse import ArgumentParser
from pathlib import Path
import re
import csv
from functools import lru_cache


def check(ok, message):
    if not ok:
        raise ValueError(message)


def parse(text):
    first,*rows=text.splitlines()
    m=re.fullmatch(r'(\d+)x(\d+) stock=(\d+) P([12]) in (\d+) plies',first)
    if m:
        w,h,k,winner,t=map(int,m.groups())
    elif (m:=re.fullmatch(r'(\d+)x(\d+) stock=(\d+) lead=(\d+) P([12]) in (\d+) plies',first)):
        w,h,count,lead,winner,t=map(int,m.groups())
        check(0<=lead<=count<=10,'invalid lead')
        k=(count,count,0,lead)
    else:
        m=re.fullmatch(r'(\d+)x(\d+) stocks=(\d+),(\d+) P([12]) in (\d+) plies',first)
        if m:
            w,h,k1,k2,winner,t=map(int,m.groups())
            k=(k1,k2)
        else:
            m=re.fullmatch(r'(\d+)x(\d+) replies=([12]) P1-walls=(\d+) allowance=(\d+) P([12]) in (\d+) plies',first)
            check(m,f'invalid header {first}')
            w,h,mode,k1,extra,winner,t=map(int,m.groups())
            check(k1+extra<=10,'too many wall responses')
            k=(k1,extra,mode)
    moves=[]
    for i,line in enumerate(rows,1):
        turn,*pair=line.split()
        check(turn==str(i)+'.' and len(pair)==min(2,t-len(moves)),f'incorrect numbering in {line}')
        moves.extend(pair)
    check(len(moves)==t,'wrong number of moves')
    return w,h,k,winner,moves


@lru_cache(maxsize=32)
def blank(w,h):
    board=frozenset((i,j) for i in range(w) for j in range(h))
    # Replay may share a prefix with thousands of other transcripts.
    # Return only immutable objects. Mutations stay local to each game.
    neighbours=tuple((p,frozenset(q for q in board if abs(q[0]-p[0])+abs(q[1]-p[1])==1)) for p in board)
    return board,neighbours

def route(neighbours,pawn,goal):
    seen={pawn}
    todo=[pawn]
    while todo:
        here=todo.pop()
        if here[1]==goal:return True
        new=neighbours[here]-seen
        seen.update(new)
        todo.extend(new)
    return False

def replay(w,h,k,winner,moves,*,complete=True):
    board,edges=blank(w,h)
    neighbours=dict(edges)
    start=[(w//2,0),(w//2,h-1)]
    goals=[h-1,0]
    stock=[k,k] if isinstance(k,int) else list(k)
    lead=stock.pop() if len(stock)==4 else 100
    mode=stock.pop() if len(stock)==3 else 0
    open_reply=False
    centers=set()
    used=0
    jumps=0
    for ply,name in enumerate(moves,1):
        msg=f'Illegal {w}x{h}/{k} move {name} at ply {ply}'
        m=re.fullmatch(r'([a-z])([1-9][0-9]*)(h|v)?',name)
        check(m,msg)
        x,y=ord(m[1])-97,int(m[2])-1
        check((x,y) in board,msg)
        mover=1-ply%2
        me,rival=start[mover],start[1-mover]
        if m[3]:
            check((stock[mover]>0 or (mover==1 and open_reply)) and (x,y) not in centers and x+1<w and y+1<h,msg)
            if mover==1 and open_reply:
                open_reply=False
            else:
                stock[mover]-=1
            if mover==winner-1:
                check(stock[1-mover]-stock[mover]<=lead,msg)
            if mover==0 and mode:
                if mode==1:
                    stock[1]+=1
                else:
                    open_reply=True
            centers.add((x,y))
            used+=1
            for offset in range(2):
                if m[3]=='h':
                    a,b=(x+offset,y),(x+offset,y+1)
                else:
                    a,b=(x,y+offset),(x+1,y+offset)
                check(b in neighbours[a] and a in neighbours[b],msg)
                neighbours[a]=neighbours[a]-{b}
                neighbours[b]=neighbours[b]-{a}
            for pawn,goal in zip(start,goals):
                check(route(neighbours,pawn,goal),msg)
        else:
            if mover==1:
                open_reply=False
            legal=set(neighbours[me]-{rival})
            if rival in neighbours[me]:
                straight=2*rival[0]-me[0],2*rival[1]-me[1]
                if straight in neighbours[rival]:
                    legal.add(straight)
                else:
                    legal.update(neighbours[rival]-{me})
            check((x,y) in legal,msg)
            jumps+=int((x,y) not in neighbours[me])
            start[mover]=(x,y)
        won=start[mover][1]==goals[mover]
        check(won==(complete and ply==len(moves)) and (not won or winner==mover+1),msg)
    return used,jumps


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('paths',nargs='*',type=Path)
    parser.add_argument('--compare',type=Path,help='also match the exact outcomes in this CSV')
    args=parser.parse_args()
    matches={}
    if args.compare:
        with args.compare.open() as f:
            for row in csv.DictReader(f):
                if row['exact_plies']:
                    case=tuple(int(row[n]) for n in ('width','height','walls_each'))
                    matches[case]=(int(row['winner'][1:]),int(row['exact_plies']))
    total=0
    paths=args.paths or sorted(Path('lines').glob('*.moves'))
    check(paths,'No sample lines found')
    for file in paths:
        w,h,k,winner,moves=parse(file.read_text())
        walls,jumps=replay(w,h,k,winner,moves)
        if args.compare:
            check(matches.get((w,h,k))==(winner,len(moves)),f'Outcome mismatch for {file}')
        print(f'{w}x{h}/{k} P{winner} in {len(moves)}, {walls} walls, {jumps} jumps')
        total+=len(moves)
    print(f'{len(paths)} lines replayed, {total} legal plies in total.')


if __name__=='__main__':
    main()
