#!/usr/bin/env python3
"""Check the union of separately verified Quoridor defenses after d6h."""
from pathlib import Path
import re,csv,argparse
from collections import Counter
import subprocess as sp
from tempfile import TemporaryDirectory
from split import after_choice
from seven import check,decode
from replay import replay
from branches import inventory,joint

def covered(stock,ply,method,*,standalone=False):
    opts=after_choice(7,7,stock,2,'d6h')
    expected={t[1]:t[0] for _,t in opts}
    check(len(expected)==70 and decode(3,2)=='d6h')
    known={}
    key=f'7-7-{stock}-{ply}.{method}'
    path=Path(f'results/coverage-{key}.log')
    rows=path.read_text().splitlines()
    check(rows[0]==f'AUDIT 7x7 stock={stock} target=P2 turns={ply//2} sign=-1 total={len(expected)} prefix=3,')
    stem='verify' if standalone else 'branch'
    part=Path(f'results/{stem}-{key}.log').read_text().strip()
    result=re.fullmatch(r'INCOMPLETE records=(\d+)',part)
    check(result,part)
    total=records=int(result[1])
    prev=0
    for line in rows[1:-1]:
        q=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(\d+)',line)
        check(q,line)
        k,idx,left,m=map(int,q.groups())
        check(k not in known and k in expected and 0<idx<=records and idx>=prev and left==len(expected)-len(known)-1)
        prev=idx
        reply=decode(m,2)
        replay(7,7,stock,1,['d6h',expected[k],reply],complete=False)
        known[k]=(reply,str(path),idx)
    last=re.fullmatch(fr'COVERED {len(known)}/{len(expected)} missing=((?:\d+,)*)',rows[-1]);check(last,rows[-1])
    missing=[int(x) for x in last[1].split(',') if x]
    check(set(missing)==expected.keys()-known.keys() and len(missing)==len(set(missing)))
    print('Opening d6h. Verified part:',len(known),'of',len(expected),'P2 replies.',records,'records.')
    return expected,known,total,key

def rebuild(key,folder):
    n,h,k,ply=map(int,key.split('.')[0].split('-'))
    check(key.endswith('.chain'))
    options=joint+' --preempt 3 --batch --prefer f1h --sprint 4 --slack 1 --limit 68000000'
    cmd=[str(folder/'stream'),*map(str,[n,h,k,2,ply//2,ply//2]),*options.split(),'--hints',f'hints/{key}.hints','--proof','-','--line','d6h']
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'watch.log'
        with path.open('w') as err,sp.Popen(cmd,stdout=sp.PIPE) as solver:
            res=sp.run([str(folder/'verify'),'--watch-deny'],stdin=solver.stdout,stdout=sp.PIPE,stderr=err)
            solver.stdout.close()
            check(solver.wait()==3 and res.returncode==3)
        check(path.read_bytes()==Path(f'results/coverage-{key}.log').read_bytes())
        check(res.stdout==Path(f'results/branch-{key}.log').read_bytes())

def combine(stock,ply,method,others,folder=None):
    check(1<=stock<=10 and ply>2 and ply%2==0 and re.fullmatch('[a-z0-9-]+',method))
    expected,known,total,key=covered(stock,ply,method)
    if folder:rebuild(key,folder)
    for name in others:
        entry,=[b for b in inventory if b.key==f'7-7-{stock}-{ply}.{name}']
        row=entry.row()
        check(entry.request()==(7,stock,2,ply,ply//2-1) and not entry.win)
        first,x,y=entry.line.split()
        ids=list(map(int,entry.encoded().split(',')))
        check(first=='d6h' and ids[0]==3 and x==expected[ids[1]] and ids[1] not in known and decode(ids[2],2)==y)
        replay(7,7,stock,1,[first,x,y],complete=False)
        if folder:entry.run(folder)
        known[ids[1]]=(y,str(row[10]),'root')
        total+=int(row[9])
        print('Additional complete branch',entry.line,row[9],'records.')
    check(known.keys()==expected.keys(), 'Uncovered replies', [expected[k] for k in expected if k not in known])
    print('7x7,',stock,'walls each. P1 prevents P2 from forcing a win through ply',ply)
    print('Checked claims',total,'replies',len(known),'of',len(expected),dict(Counter(v[0] for v in known.values())))
    return [('d6h',v,*known[k]) for k,v in expected.items()]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--csv',type=Path)
    p.add_argument('--rebuild',action='store_true')
    p.add_argument('--bin',type=Path,default=Path('build'))
    p.add_argument('--stock',type=int,default=9)
    p.add_argument('--ply',type=int,default=36)
    p.add_argument('--method',default='chain')
    p.add_argument('--extras',nargs='+',default=['e1h-sharp-1'])
    opt=p.parse_args()
    rows=combine(opt.stock,opt.ply,opt.method,opt.extras,opt.bin if opt.rebuild else None)
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('opening P2 P1_response coverage_source record'.split());w.writerows(rows)
