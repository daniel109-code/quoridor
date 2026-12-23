#!/usr/bin/env python3
"""Find the smallest set of second pawn destinations preserving a P1 forced win.

Use sweep's saved zero- and one-wall matrices. Enumerate the legal moves with
the separate Python rules implementation. No recommendation is made for
subsequent moves or for minimizing the number of plies.
"""
import csv
from argparse import ArgumentParser
from itertools import combinations
from pathlib import Path
from validate import solve

def label(cell):
    return chr(97+cell[0])+str(cell[1]+1)

def destinations(grid,p,q):
    out=grid[p]-{q}
    if q in grid[p]:
        landing=(2*q[0]-p[0],2*q[1]-p[1])
        out |= {landing} if landing in grid[q] else grid[q]-{p}
    return out

def analyze(path):
    header,data=path.read_bytes().split(b'\n',1)
    tag,*values=header.split()
    w,h,k=map(int,values)
    assert tag==b'OP1' and w>=3 and h>=5 and k>=1
    n=w*h
    pairs={(x,y):i for i,(x,y) in enumerate((x,y) for x in range(n-w)
                                             for y in range(w,n) if x!=y)}
    walls=[label((i,j))+o for o in 'hv' for j in range(h-1) for i in range(w-1)]
    offset={name:i*len(pairs) for i,name in enumerate(walls+[''])}
    assert len(data)==len(offset)*len(pairs)
    def slot(p):return p[0]+w*p[1]
    def reverse(p):return p[0]+w*(h-1-p[1])
    def winner(p,q,wall,p1turn,spent_by_first=False):
        # With one wall spent the lower-stock player's index is zero.
        # With equal stocks on the empty board both indices are zero.
        mirror=wall[0]+str(h-int(wall[1:-1]))+wall[-1] if wall else ''
        u=data[offset[wall]+pairs[slot(p),slot(q)]]
        v=data[offset[mirror]+pairs[reverse(q),reverse(p)]]
        first=(u//16 if p1turn else u%16)<=int(bool(wall) and not spent_by_first)
        second=(v%16 if p1turn else v//16)<=int(bool(wall) and spent_by_first)
        assert not(first and second)
        return 'P1' if first else 'P2' if second else 'D'
    *_,layout=solve(w,h,0,0)
    all_walls,grid,_=layout(frozenset())
    assert set(all_walls)==set(walls)
    a=(w//2,0)
    b=(w//2,h-1)
    p=(w//2,1)
    assert p in destinations(grid,a,b)
    if winner(p,b,'',False)!='P1':
        raise ValueError(f'{path} does not have a winning forward opening')
    replies=[(label(q),q,'') for q in sorted(destinations(grid,b,p))]
    replies.extend((wall,b,wall) for wall in walls)
    table={}
    for reply,q,wall in replies:
        _,adj,allowed=layout(frozenset([wall]) if wall else frozenset())
        assert p in allowed[0] and q in allowed[1]
        assert winner(p,q,wall,True)=='P1'
        table[reply]={label(r):winner(r,q,wall,False) for r in destinations(adj,p,q)}
    candidates=set().union(*(set(row) for row in table.values()))
    order=[label((p[0]+i,p[1]+j)) for i,j in [(0,1),(1,0),(-1,0),(0,-1)]]
    moves=[m for m in order if m in candidates]+sorted(candidates-set(order))
    plans=[]
    for r in range(1,len(moves)+1):
        plans=[s for s in combinations(moves,r) if
               all(any(row.get(m)=='P1' for m in s) for row in table.values())]
        if plans:break
    unit='wall' if k==1 else 'walls'
    print(f'{w}x{h} with {k} {unit} each, opening {label(p)}. {len(replies)} legal replies, '
          'minimum covers', ' or '.join(' '.join(t) for t in plans) or 'none')
    if plans:
        for i,m in enumerate(plans[0]):
            need=[reply for reply,row in table.items() if row.get(m)=='P1'
                  and all(row.get(f)!='P1' for f in plans[0][:i])]
            print('  ',m,len(need),('after '+' '.join(need)) if len(need)<=12 else '')
            if i==0:
                for s in ('P2','D','illegal'):
                    skip=[reply for reply,row in table.items() if row.get(m,'illegal')==s]
                    if skip:print('   ',m,s,'after',*skip)
    must_wall=[r for r,v in table.items() if 'P1' not in v.values()]
    if must_wall:
        print('  A wall is necessary after',*must_wall)
    pawn={r:q for r,q,wall in replies if not wall}
    for reply,row in table.items():
        choice=next((m for m in plans[0] if row.get(m)=='P1'),'') if plans else ''
        extra={}
        if not plans:
            choice=next((m for m in moves if row.get(m)=='P1'),'')
            if not choice and reply in pawn:
                extra={wall:winner(p,pawn[reply],wall,False,True) for wall in walls}
                good=[wall for wall in walls if extra[wall]=='P1']
                assert good
                print('  Winning walls after',reply,*good)
                choice=good[0]
        for m in moves:
            yield w,h,k,label(p),reply,choice,m,row.get(m,'illegal')
        for m,v in extra.items():
            yield w,h,k,label(p),reply,choice,m,v

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('paths',nargs='*',type=Path)
    parser.add_argument('--csv',type=Path)
    args=parser.parse_args()
    paths=args.paths or sorted(Path('results').glob('*.op1'))
    rows=[row for path in paths for row in analyze(path)]
    if args.csv:
        with args.csv.open('w',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(('width','height','walls_each','opening','reply','recommendation','candidate','outcome'))
            writer.writerows(rows)

if __name__=='__main__':main()
