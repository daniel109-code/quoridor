#!/usr/bin/env python3
"""Check all one-wall scores from two-wall positions and recover forced wall replies."""
from argparse import ArgumentParser
import csv
from itertools import combinations
from pathlib import Path
from firstwall import destinations, cell, label
from validate import solve


def require(good,*context):
    if not good:raise ValueError(*context)


class Pairs:
    def __init__(self,path):
        header,body=path.read_bytes().split(b'\n',1)
        magic,w,h,k,total=header.decode().split()
        w,h,k,total=map(int,(w,h,k,total))
        require(magic=='PAIR1' and w>=3 and h>=3 and 2<=total<=2*k<=28,header)
        self.w,self.h,self.k,self.total=w,h,k,total
        names=[label((x,y))+d for d in 'hv' for y in range(h-1) for x in range(w-1)]
        self.names=names
        self.splits=[list(range(max(0,total-j-k),min(k,total-j)+1)) for j in range(3)]
        width=len(self.splits[2])
        require(width<15,width)
        _,_,_,_,_,self.layout=solve(w,h,0,0)
        squares=[(i,j) for j in range(h) for i in range(w)]
        self.pairs=[(p,q) for p in squares[:-w] for q in squares[w:] if p!=q]
        self.index={pq:j for j,pq in enumerate(self.pairs)}
        self.scores={}
        m=len(self.pairs)
        offset=0
        for i,j in combinations(range(len(names)),2):
            a,b=names[i],names[j]
            if b not in self.layout(frozenset([a]))[0]:continue
            require(body[offset:offset+2]==bytes((i,j)),'wall pair',a,b)
            row=body[offset+2:offset+m+2]
            require(len(row)==m,'short file')
            offset+=m+2
            _,_,(r,s)=self.layout(frozenset((a,b)))
            for (p,q),score in zip(self.pairs,row):
                if p in r and q in s:
                    require(max(score>>4,score&15)<=width,'invalid score',a,b,p,q,score)
                else:
                    require(score==255,'unreachable pawn',a,b,p,q,score)
            self.scores[a,b]=self.scores[b,a]=row
        require(offset==len(body),'trailing pair bytes')
        self.flip={a:a[0]+str(h-int(a[1:-1]))+a[-1] for a in names}
        mirror={a:chr(97+w-2-(ord(a[0])-97))+a[1:] for a in names}
        turn=[self.index[self.rev(q),self.rev(p)] for p,q in self.pairs]
        reflect=[self.index[(w-1-x,y),(w-1-u,v)] for (x,y),(u,v) in self.pairs]
        for (a,b),scores in self.scores.items():
            if a>b:continue
            other=self.scores[self.flip[a],self.flip[b]]
            across=self.scores[mirror[a],mirror[b]]
            for j,s in enumerate(scores):
                r=other[turn[j]]
                require(s==across[reflect[j]],'asymmetric score',a,b,j)
                require((s==255)==(r==255) and (s>>4)+(r&15)>=width and (r>>4)+(s&15)>=width,
                        'inconsistent winners',a,b,j)
        self.layout.cache_clear()

    def rev(self,p):
        return p[0],self.h-1-p[1]

    def outcome(self,p,q,a,b,p1,stock1):
        m=self.scores[a,b][self.index[p,q]]
        if m==255:return None
        n=self.scores[self.flip[a],self.flip[b]][self.index[self.rev(q),self.rev(p)]]
        split=self.splits[2]
        i=split.index(stock1)
        first=(m>>4 if p1 else m&15)<=i
        second=(n&15 if p1 else n>>4)<len(split)-i
        require(not(first and second))
        return 'P1' if first else 'P2' if second else 'D'

    def check(self,path):
        """Use one bit per stock split and an independent Python pawn graph."""
        head,body=path.read_bytes().split(b'\n',1)
        w,h,k,total=self.w,self.h,self.k,self.total
        require(head==f'OP2 {w} {h} {k} {total}'.encode() or
                total==2*k and head==f'OP1 {w} {h} {k}'.encode(),head)
        n=len(self.pairs)
        require(len(body)==(1+len(self.names))*n,'one-wall size')
        split=self.splits[1]
        child=self.splits[2]
        full=(1<<len(split))-1
        # A chooses one winning wall. For B every legal wall must preserve A's win.
        some=[sum(1<<j for j,a in enumerate(split) if a and a-1>=child[0]+t)
              for t in range(len(child)+1)]
        every=[sum(1<<j for j,a in enumerate(split) if total-1==a or a>=child[0]+t)
               for t in range(len(child)+1)]
        mask=[sum(1<<j for j in range(t,len(split))) for t in range(len(split)+1)]
        for pos,a in enumerate(self.names):
            options,adj,_=self.layout(frozenset([a]))
            first=[0]*n
            need=[full]*n
            for b in options:
                for j,v in enumerate(self.scores[a,b]):
                    if v!=255:
                        first[j]|=some[v&15]
                        need[j]&=every[v>>4]
            # Index n is an immediate finish, with constant values for A and B.
            one=[[self.index.get((m,q),n) for m in destinations(adj,p,q)] for p,q in self.pairs]
            two=[[self.index.get((p,m),n) for m in destinations(adj,q,p)] for p,q in self.pairs]
            first.append(0)
            second=[0]*n+[full]
            while True:
                changed=False
                for j in range(n):
                    v=first[j]
                    for i in one[j]:v|=second[i]
                    if v!=first[j]:first[j]=v;changed=True
                for j in range(n):
                    v=need[j]
                    for i in two[j]:v&=first[i]
                    if v!=second[j]:second[j]=v;changed=True
                if not changed:break
            for j,v in enumerate(body[pos*n:(pos+1)*n]):
                require(max(v>>4,v&15)<=len(split) and first[j]==mask[v>>4] and second[j]==mask[v&15],
                        'one-wall mismatch',a,self.pairs[j])
        return len(self.names)*len(split)*n*2

    def recommend(self,p,q,a,k):
        """A response with no more P1 stock and at least as much P2 stock also wins."""
        u=min(k-1,self.total-2-(k-1),self.k)
        if u not in self.splits[2]:return []
        return [b for b in self.names if (a,b) in self.scores and self.outcome(p,q,a,b,False,u)=='P1']


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('paths',nargs='*',type=Path)
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--first',type=Path,default=Path('firstwall.csv'))
    args=parser.parse_args()
    paths=args.paths or sorted(Path('results/supplies').glob('*.pair'))
    with args.first.open() as f:
        missing=[r for r in csv.DictReader(f) if not r['winning_pawn_moves']]
    evidence={}
    for path in paths:
        t=Pairs(path)
        count=t.check(path.with_suffix('.op2'))
        print(f'{path.name}  {len(t.scores)//2:,} wall pairs, {count:,} one-wall positions checked.')
        for r in missing:
            w,h,k=map(int,(r['width'],r['height'],r['walls_each']))
            if (t.w,t.h)!=(w,h):continue
            p,q,a=r['P1'],r['P2'],r['first_wall']
            choices=t.recommend(cell(p),cell(q),a,k)
            if choices:
                u=min(k-1,t.total-2-(k-1),t.k)
                for b in choices:
                    evidence.setdefault((w,h,k,p,q,a,b),(u,t.total-2-u,path.name))
    print(len({x[:-1] for x in evidence}),'wall-only positions with a winning reply,',len(evidence),'responses.')
    if args.csv:
        with args.csv.open('w',newline='') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow('width height walls_each P1 P2 first_wall reply P1_remaining P2_remaining source'.split())
            for key,proof in sorted(evidence.items()):writer.writerow(key+proof)


if __name__=='__main__':main()
