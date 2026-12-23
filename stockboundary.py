#!/usr/bin/env python3
"""Check all splits of a fixed stock total on disk and optionally extract the equal split."""
from argparse import ArgumentParser
from pathlib import Path
from article import parse_moves,values
from boundary import count,fixed_counts


def read_totals(path,w,h,k,total):
    head,*sections=path.read_text().split('\nstocks ')
    if head!=f'width={w} height={h} walls={k}':
        raise ValueError(f'Bad board header in {path}')
    out={}
    for s in sections:
        stocks,*moves=s.splitlines()
        a,b=map(int,stocks.split())
        if (a,b) in out:raise ValueError(f'Duplicate section in {path}')
        out[a,b]=parse_moves(moves,(w,h,a),path.suffix=='.txt',path)
    if set(out)!={(u,total-u) for u in range(k+1) if 0<=total-u<=k}:
        raise ValueError(f'Missing allocation in {path}')
    return out


def check_counts(w,h,k,total,log):
    last=min(total,(w-1)*(h-1))
    geom=count(w,h,last)
    fixed=fixed_counts(w,h,last)
    widths=[min(k,total-l)-max(0,total-l-k)+1 for l in range(last+1)]
    lines=[line.split() for line in log.read_text().splitlines() if line.startswith('done ')]
    assert [int(r[1]) for r in lines]==list(range(last,-1,-1))
    for l,row in enumerate(reversed(lines)):
        assert int(row[3])*2==geom[l]+fixed[l]
        assert int(row[5])%(2*widths[l])==0
    print(f'{len(geom)} layers, {sum(geom):,} layouts, {sum(fixed):,} symmetric and {(sum(geom)+sum(fixed))//2:,} after reflection.')
    print(f'{sum(int(r[5]) for r in lines):,} nonterminal positions counting turns and splits.')


def check_root(data,solution=None,logs=True,write=None):
    if solution is None:solution=data.with_suffix('.wdl')
    header,payload=data.read_bytes().split(b'\n',1)
    tag,*numbers=header.decode().split()
    assert tag=='OP2' and len(numbers)==4
    w,h,k,total=map(int,numbers)
    assert w>=3 and h>=3 and 0<total<=2*k<=28
    if logs:check_counts(w,h,k,total,solution.with_suffix('.wlog'))
    ref=read_totals(solution,w,h,k,total)
    n=w*h
    pairs=[(x,y) for x in range(n-w) for y in range(w,n) if x!=y]
    names=[chr(97+i)+str(j+1)+orientation for orientation in 'hv'
           for j in range(h-1) for i in range(w-1)]
    size=len(pairs)
    assert len(payload)==size*(len(names)+1)
    rows=[dict(zip(pairs,payload[i:i+size])) for i in range(0,len(payload),size)]
    root=rows.pop()
    by_wall=dict(zip(names,rows))
    def flip(p):return p//w*w+w-1-p%w
    def rev(p):return n-1-flip(p)
    def base(l):return max(0,total-l-k)
    def width(l):return min(k,total-l)-base(l)+1
    opp={}
    for name in names:
        i=ord(name[0])-97
        j=int(name[1:-1])
        opposite=chr(97+w-2-i)+name[1:]
        across=name[0]+str(h-j)+name[-1]
        opp[name]=across
        for x,y in pairs:
            v=by_wall[name][x,y]
            assert v%16<=width(1) and v//16<=width(1)
            assert v==by_wall[opposite][flip(x),flip(y)]
            u=by_wall[across][rev(y),rev(x)]
            assert v%16+u//16>=width(1)
            assert v//16+u%16>=width(1)
    for v in root.values():
        assert v%16<=width(0) and v//16<=width(0)
    adj=[{b for b in range(n) if abs(a//w-b//w)+abs(a%w-b%w)==1}
         for a in range(n)]
    def destinations(x,y):
        out=adj[x]-{y}
        if y in adj[x]:
            straight=2*y-x
            out=out|({straight} if straight in adj[y] else adj[y]-{x})
        return out
    # Compute sets of winning pairs for P1 for each split from scratch.
    # A P1 wall transfers one P1 wall to the board. A P2 wall leaves a intact.
    wins={}
    for a,b in ref:
        first=set()
        second=set()
        front=set()
        must=set()
        for x,y in pairs:
            if a and any(by_wall[s][x,y]%16<=a-1-base(1) for s in names):
                front.add((x,y))
            if not b or all(by_wall[s][x,y]//16<=a-base(1) for s in names):
                must.add((x,y))
        while True:
            prior=len(first)+len(second)
            for x,y in pairs:
                if (x,y) in front or any(z>=n-w or (z,y) in second for z in destinations(x,y)):
                    first.add((x,y))
            for x,y in must:
                if all((x,z) in first for z in destinations(y,x)):
                    second.add((x,y))
            if prior==len(first)+len(second):break
        for p in pairs:
            assert (root[p]//16<=a-base(0))==(p in first)
            assert (root[p]%16<=a-base(0))==(p in second)
        wins[a,b]=first,second
    start=w//2
    end=n-w+start
    num=0
    for (a,b),expected in sorted(ref.items()):
        first,second=wins[a,b]
        other0,other1=wins[b,a]
        for x,y in pairs:
            assert not ((x,y) in first and (rev(y),rev(x)) in other1)
            assert not ((x,y) in second and (rev(y),rev(x)) in other0)
        def outcome(p,q):
            assert not(p and q)
            return 'P1' if p else 'P2' if q else 'D'
        score={'root':outcome((start,end) in first,(start,end) in other1)}
        for z in destinations(start,end):
            score[chr(97+z%w)+str(z//w+1)]=outcome((z,end) in second,(start,rev(z)) in other0)
        if a:
            for slot in names:
                score[slot]=outcome(by_wall[slot][start,end]%16<=a-1-base(1),
                                    by_wall[opp[slot]][start,end]//16<=b-base(1))
        assert score==values(expected)
        num+=len(score)-1
        print(f'{w}x{h} stocks {a} and {b}. {score["root"]} with {sum(v==score["root"] for v in score.values())-1} best openings.')
    print(f'{len(ref)} allocations, {len(ref)*len(pairs)*2:,} empty-board positions and {num:,} openings checked.')
    if write is not None:
        assert total%2==0 and logs
        m=total//2
        dest=write/f'{w}-{h}-{m}'
        dest.parent.mkdir(parents=True,exist_ok=True)
        for suffix in ['.wdl','.wlog','.op1']:
            if dest.with_suffix(suffix).exists():raise FileExistsError(dest.with_suffix(suffix))
        # Project onto the ordinary stock interval at 0 and 1 wall down.
        def translate(v,l):
            delta=m-l-base(l)
            return max(0,min(v-delta,l+1))
        encoded=bytearray(f'OP1 {w} {h} {m}\n'.encode())
        for i,v in enumerate(payload):
            l=int(i//size<len(names))
            encoded.append(16*translate(v//16,l)+translate(v%16,l))
        dest.with_suffix('.op1').write_bytes(encoded)
        dest.with_suffix('.wdl').write_text(f'width={w} height={h} walls={m}\n'+''.join(
            f'{key} {value[0]}\n' for key,value in ref[m,m].items()))
        # Give the position counts for the equal-stock subgame. Times, I/O
        # and fixed point iterations in the original refer to the full batch.
        lines=[f'Projection from {solution.name}. Counts for equal stocks only.\n']
        for line in solution.with_suffix('.wlog').read_text().splitlines():
            if line.startswith('done '):
                row=line.split()
                l=int(row[1]); original=width(l)
                projected=min(m,total-l)-max(0,total-l-m)+1
                assert int(row[5])%original==0
                lines.append(' '.join(row[:5])+f' {int(row[5])//original*projected}\n')
        dest.with_suffix('.wlog').write_text(''.join(lines))
    return ref


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('data',nargs='*',type=Path)
    ap.add_argument('--extract',type=Path)
    args=ap.parse_args()
    for path in args.data or sorted(Path('results/supplies').glob('*.op2')):
        check_root(path,write=args.extract)
