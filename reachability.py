#!/usr/bin/env python3
"""Compute reachable nonterminal counts, and compare with independent small games."""
from argparse import ArgumentParser
import csv
from pathlib import Path
from subprocess import check_output
from count import count

def check(ok,details='check failed'):
    if not ok:raise ValueError(details)

def empty(n):
    """Breadth first search of the pawn-only, nonterminal, alternating game."""
    cells=range(n*n)
    neighbors=[{j for j in cells if abs(j%n-i%n)+abs(j//n-i//n)==1} for i in cells]
    start=(n//2,n*(n-1)+n//2,0)
    todo=[start]
    dist={start:0}
    for v in todo:
        a,b,t=v
        x,y=(b,a) if t else (a,b)
        nxt=neighbors[x]-{y}
        if y in neighbors[x]:
            z=2*y-x
            nxt|={z} if z in neighbors[y] else neighbors[y]-{x}
        for z in nxt:
            if z//n==(0 if t else n-1):continue
            u=(a,z,0) if t else (z,b,1)
            if u not in dist:
                todo.append(u)
                dist[u]=dist[v]+1
    expected=2*((n*(n-1))**2-n*(n-2))
    check(len(dist)==expected,(n,len(dist),expected))
    print(f'{n}×{n} empty grid, all {expected:,} states reached in at most {max(dist.values())} moves.')
    return expected

def read(text):
    rows={}
    for line in text.splitlines():
        key,n,h,*values=line.split()
        n=int(n)
        check(n==int(h) and 3<=n<=7)
        check(key in ('pairs','home','missing0','missing1'))
        check(len(values)==(11 if key.startswith('missing') else 21))
        r=rows.setdefault(n,{})
        check(key not in r)
        r[key]=list(map(int,values))
    check(sorted(rows)==list(range(3,8)) and all(len(r)==4 for r in rows.values()))
    return rows

def analyze(rows):
    states={}
    layer=[]
    for n,r in sorted(rows.items()):
        geometry=count(n,n,20)
        pairs,home=r['pairs'],r['home']
        defect=[a+b for a,b in zip(r['missing0'],r['missing1'])]
        check(defect[0]==0 and 2*pairs[0]==empty(n))
        check(sum(geometry)*n**4<2**64)
        for i,v in enumerate(geometry):
            check(0<=home[i]<=v and home[i]<=pairs[i]<=v*pairs[0],(n,i))
            if i<=10:check(0<=defect[i]<=pairs[i])
            layer.append([n,i,v,home[i],pairs[i],*( [r['missing0'][i],r['missing1'][i]] if i<=10 else ['',''])])
        for k in range(11):
            possible=2*sum((min(i,2*k-i)+1)*pairs[i] for i in range(2*k+1))
            absent=2*sum(defect[1:k+1])
            states[n,k]=[n,k,possible,absent,possible-absent]
            log=Path(f'results/{n}-{n}-{k}.wlog')
            if log.is_file():
                counts={int(v[1]):int(v[5]) for v in map(str.split,log.read_text().splitlines()) if v and v[0]=='done'}
                for i,value in counts.items():
                    check(value==2*(min(i,2*k-i)+1)*pairs[i],(n,k,i,value))
        print(f'{n}×{n} ten each, {sum(home):,} layouts legal at home. '
              f'{possible:,} path-valid, {absent:,} impossible, {possible-absent:,} reachable states.')
    for n in (8,9):empty(n)
    return states,layer

def audit(folder,rows):
    total=0
    for n,cap in zip(range(3,8),(20,20,20,5,4)):
        geo=count(n,n,cap)
        s=check_output([folder/'auditreachable',str(n),str(n),str(cap)],text=True)
        for i,line in enumerate(s.splitlines()):
            w,h,j,g,b,p,x,y=map(int,line.split())
            check((w,h,j,g)==(n,n,i,geo[i]),line)
            r=rows[n]
            check([b,p]==[r['home'][i],r['pairs'][i]],line)
            if i<=10:check([x,y]==[r['missing0'][i],r['missing1'][i]],line)
            total+=g
        check(len(s.splitlines())==cap+1)
        print(f'{n}×{n} individual enumeration through {cap} walls matched.')
    print(f'Checked {total:,} layouts by flood fill and pawn moves.')

def graphs(states):
    import validate,gc
    for n,k in [(3,i) for i in range(11)]+[(4,1),(4,2),(5,1)]:
        queue,edges,first,result,dist,layout=validate.solve(n,n,k,k)
        got=sum(a[1]<n-1 and b[1]>0 for a,b,*_ in queue)
        check(got==states[n,k][-1],(n,k,got,states[n,k]))
        print(f'Forward graph {n}×{n} stock {k} matched {got:,} nonterminal positions.')
        layout.cache_clear()
        del queue,edges,first,result,dist,layout
        gc.collect()

if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--bin',type=Path,default=Path('build'))
    args.add_argument('--regenerate',action='store_true')
    args.add_argument('--graphs',action='store_true')
    args.add_argument('--audit',action='store_true')
    args.add_argument('--csv',type=Path)
    args.add_argument('--layers',type=Path)
    opt=args.parse_args()
    rows=read(Path('results/reachable.dat').read_text())
    if opt.regenerate:
        check(rows==read(''.join(check_output([opt.bin/'reachable',str(n)],text=True) for n in rows)))
        print('Cell and wall connectivity counts agree. Reproduced all transfer tables.')
    states,layer=analyze(rows)
    if opt.audit:audit(opt.bin,rows)
    if opt.graphs:graphs(states)
    def write(path,fields,rows):
        if not path:return
        with path.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(fields.split())
            w.writerows(rows)
    write(opt.csv,'board walls_each path_valid excluded reachable',states.values())
    write(opt.layers,'board placed geometric home path_valid_pawn_pairs missing_isolated missing_occupied',layer)
