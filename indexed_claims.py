#!/usr/bin/env python3
"""Sparse index of verified 7x7 continuations. Test each hit against --lookup."""
import argparse, csv, re, struct, itertools
from collections import defaultdict, Counter
from pathlib import Path
import subprocess as sp
from seven import decode, check
from seven_order import play, WALLS, CELLS, Position
from seven_progress import reflected
from first_reuse import targets, requests
from order_gate import finish_now
from replay import replay

ACTIONS={decode(i,2):i for i in [*range(36),*range(64,100),*range(128,177)]}
FOOTPRINT={m:1<<ACTIONS[m] for m in WALLS}
POINTS={m:ACTIONS[m]-128 for m in CELLS}
LAYOUT=struct.Struct('<7Q')

class Catalog:
    def __init__(self):
        self.by=defaultdict(list)
        self.n=Counter()
    def read(self,file,label=None):
        data=Path(file).read_bytes()
        last=0
        for num,h,v,j,k,others,fields in LAYOUT.iter_unpack(data):
            x,t,d,r,c,act=fields.to_bytes(8,'little')[:6]
            need=h|(v<<64)
            avoid=j|(k<<64)
            check(num>last and t in (0,1) and 0<d<=30 and 0<=r<=5 and 2<=c<=5)
            check(0<=x<49 and 0<others<1<<49 and not ((1<<x)&others))
            check(not (avoid&need) and need.bit_count()<=3)
            reply=decode(act,2) if act!=255 else ''
            self.by[x,t,c,need].append((num,d,r,others,avoid,reply,label))
            self.n[c]+=1
            last=num
    def find(self,s,d):
        x=POINTS[s.pawns[1]]
        y=1<<POINTS[s.pawns[0]]
        b,a=s.stock
        w=sum(FOOTPRINT[m] for m in s.walls)
        h=w
        while True:
            if h.bit_count()<=3:
                for c in range(max(b,2),6):
                    for row in self.by.get((x,s.who,c,h),()):
                        num,depth,r,others,avoid,reply,label=row
                        if depth<=d and r<=a and others&y and not w&avoid:
                            yield num,depth,reply,label
            if not h:break
            h=(h-1)&w
    def best(self,s,d):
        # Both orientations are exact. Use the fastest known continuation.
        match=min(self.find(s,d),key=lambda q:q[1],default=None)
        flip=min(self.find(s.flip(),d),key=lambda q:q[1],default=None)
        if flip and (not match or match[1]>flip[1]):
            num,depth,move,src=flip
            return num,depth,reflected(move) if move else '',src,True
        if match:return (*match,False)
        return None

def queries(work):
    keys=targets()
    seen={play(seq) for seq in keys}
    for path in work:
        for row in csv.DictReader(open(path)):
            if row['target_ply'] not in ('54','60'):continue
            base=tuple(row['prefix'].split())
            for m in row['P1_next'].split():
                for q in (base,(*base,m)):
                    for seq in (q,tuple(map(reflected,q))):
                        state=play(seq)
                        if state not in seen:
                            seen.add(state)
                            keys.append(seq)
    return keys

def lookup(catalog,keys):
    found={}
    for i,seq in enumerate(keys):
        s=play(seq)
        if len(s.walls)>3:continue
        row=min(catalog.find(s,30-len(seq)//2),default=None)
        if row:
            num,d,m,src=row
            if s.who and m:
                replay(7,7,5,2,[*seq,m],complete=m in finish_now(s))
            found[i]=(num,d,m)
    return found

def compare(opt,keys,found):
    requests(opt.query,keys)
    with sp.Popen(['zstd','-qdc',opt.proof],stdout=sp.PIPE) as unzip:
        result=sp.run([opt.verify,'--lookup',opt.query],stdin=unzip.stdout,capture_output=True)
        unzip.stdout.close()
        check(unzip.wait()==0 and result.returncode in (0,3))
    lines=result.stderr.decode().splitlines()
    check(result.stdout.startswith((b'INCOMPLETE records=',b'ACCEPT_BRANCH',b'ACCEPT ')))
    check(lines[0]==f'REQUESTS 7x7 stock=5 target=P2 sign=1 total={len(keys)}')
    seen={}
    for s in lines[1:-1]:
        hit=re.fullmatch(r'FOUND (\d+) records=(\d+) bound=(\d+) reply=(-?\d+)',s)
        check(hit,s)
        i,num,d,m=map(int,hit.groups())
        check(i not in seen and 0<=i<len(keys))
        seen[i]=(num,d,decode(m,2) if m>=0 else '')
    check(lines[-1]==f'MATCHED {len(seen)}/{len(keys)}')
    check(seen==found,len(seen),len(found),list(seen.keys()^found.keys())[:5])
    print('Independent lookup matched every query, claim, bound and reply.',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path,nargs='+')
    p.add_argument('--tasks',type=Path,action='append',default=[])
    p.add_argument('--proof',type=Path)
    p.add_argument('--query',type=Path)
    p.add_argument('--verify',type=Path,default=Path('build/verify'))
    opt=p.parse_args()
    cat=Catalog()
    for path in opt.input:cat.read(path,path.name)
    print('Indexed',sum(cat.n.values()),'claims by opposing stock',dict(cat.n),flush=True)
    keys=queries(opt.tasks)
    found=lookup(cat,keys)
    print('Queries',len(keys),'hits',len(found),'by ply and player',dict(Counter((len(keys[i]),1+len(keys[i])%2) for i in found)),flush=True)
    if opt.proof:
        check(len(opt.input)==1 and opt.query)
        compare(opt,keys,found)
if __name__=='__main__':main()
