#!/usr/bin/env python3
"""Check layout counts and recompute the empty-board phase from one-wall tables.

This checks the final recurrence, not the contents of all the larger layers.
"""
from pathlib import Path
from argparse import ArgumentParser
from collections import defaultdict
from count import count
from article import read


def fixed_counts(w,h,last):
    """Count all compatible layouts symmetric across the center file."""
    width=w-1
    pal=[m for m in range(1<<width)
         if f'{m:0{width}b}'==f'{m:0{width}b}'[::-1]]
    rows=[(v,(v|z).bit_count()) for v in pal for z in pal
          if not z&v and not z&(z<<1)]
    freq={(0,0):1}
    for _ in range(h-1):
        more=defaultdict(int)
        for (prev,total),n in freq.items():
            for vert,weight in rows:
                if prev&vert or total+weight>last:
                    continue
                more[vert,total+weight]+=n
        freq=more
    return [sum(n for (_,k),n in freq.items() if k==t) for t in range(last+1)]


def check_counts(w,h,k,path):
    lines=[line.split() for line in path.read_text().splitlines() if line.startswith('done ')]
    actual={int(words[1]):int(words[3]) for words in lines}
    assert sorted(actual)==list(range(2*k+1))
    geom=count(w,h,2*k)
    symmetric=fixed_counts(w,h,2*k)
    for i,(all_count,fixed) in enumerate(zip(geom,symmetric)):
        assert all_count+fixed==2*actual[i],(i,all_count,fixed,actual[i])
    states=sum(int(words[5]) for words in lines)
    print(f'{len(geom)} layers agree with the independent counts. {sum(geom):,} layouts, '
          f'{sum(symmetric):,} symmetric, {sum(actual.values()):,} after reflection.')
    print(f'The layer logs record {states:,} positions including stock splits and turns.')


def check_root(data,solution,check_logs=True):
    label,payload=data.read_bytes().split(b'\n',1)
    tag,*numbers=label.decode().split()
    assert tag=='OP1' and len(numbers)==3
    w,h,k=map(int,numbers)
    assert w>=3 and h>=3 and k>=1
    n=w*h
    if check_logs:
        check_counts(w,h,k,solution.with_suffix('.wlog'))
    ref=read(solution,(w,h,k))
    pairs=[(x,y) for x in range(n-w) for y in range(w,n) if x!=y]
    wall_names=[chr(97+i)+str(j+1)+orientation for orientation in 'hv'
                for j in range(h-1) for i in range(w-1)]
    size=len(pairs)
    assert len(payload)==size*(len(wall_names)+1)
    values=[dict(zip(pairs,payload[i:i+size])) for i in range(0,len(payload),size)]
    root=values.pop()
    by_wall=dict(zip(wall_names,values))
    def flip(p):
        return p//w*w+w-1-p%w
    def reverse(p):
        return n-1-flip(p)
    info={}
    for name in wall_names:
        i=ord(name[0])-97
        j=int(name[1:-1])
        opposite=chr(97+w-2-i)+name[1:]
        across=name[0]+str(h-j)+name[-1]
        for x,y in pairs:
            v=by_wall[name][x,y]
            assert v in {0,1,2,16,17,18,32,33,34}
            assert v==by_wall[opposite][flip(x),flip(y)]
            # At one wall, either P1 has spent it and has the lower
            # stock (index 0), or P2 has spent it (index 1).
            p1=v%16==0
            p2=by_wall[across][reverse(y),reverse(x)]//16<=1
            assert not (p1 and p2)
            info[name,x,y]=int(p1)-int(p2)
    adj=[{b for b in range(n) if abs(a//w-b//w)+abs(a%w-b%w)==1}
         for a in range(n)]
    def destinations(x,y):
        out=adj[x]-{y}
        if y in adj[x]:
            straight=2*y-x
            out=out|({straight} if straight in adj[y] else adj[y]-{x})
        return out
    # Compute the least P1 attractor only. Its vertically reflected
    # counterpart decides P2 wins, leaving draws unresolved by either.
    first=set()
    second=set()
    front=set()
    must=set()
    for x,y in pairs:
        if any(by_wall[slot][x,y]%16==0 for slot in wall_names):
            front.add((x,y))
        if all(by_wall[slot][x,y]//16<=1 for slot in wall_names):
            must.add((x,y))
    while True:
        old=len(first)+len(second)
        for x,y in pairs:
            if (x,y) in front or any(z>=n-w or (z,y) in second for z in destinations(x,y)):
                first.add((x,y))
        for x,y in must:
            if all((x,z) in first for z in destinations(y,x)):
                second.add((x,y))
        if old==len(first)+len(second):
            break
    for x,y in pairs:
        assert root[x,y]==16*((x,y) not in first)+((x,y) not in second)
        assert not ((x,y) in first and (reverse(y),reverse(x)) in second)
        assert not ((x,y) in second and (reverse(y),reverse(x)) in first)
    start=w//2
    end=n-w+start
    score={'root':int((start,end) in first)-int((start,end) in second)}
    for dest in destinations(start,end):
        score[chr(97+dest%w)+str(dest//w+1)]=int((dest,end) in second)-int((start,reverse(dest)) in first)
    for name in wall_names:
        score[name]=info[name,start,end]
    lookup={1:'P1',0:'D',-1:'P2'}
    assert {s:lookup[v] for s,v in score.items()}=={s:q[0] for s,q in ref.items()}
    print(f'{w}x{h} with {k} walls each. All {2*len(pairs):,} empty-board positions '
          f'and all {len(score)-1} openings agree. Root {lookup[score["root"]]}.')
    print('Best openings',*(s for s,v in score.items() if s!='root' and v==score['root']))


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('data',nargs='*',type=Path)
    args=ap.parse_args()
    for path in args.data or sorted(Path('results').glob('*.op1')):
        check_root(path,path.with_suffix('.wdl'))
