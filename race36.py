#!/usr/bin/env python3
"""Read the P1 responses from one checked 7x7 defense beginning with d6h."""
from pathlib import Path
import re,csv,argparse
from collections import Counter
from split import after_choice
from seven import check,decode
from replay import replay

def table(stock=10,ply=36,method='chain'):
    check(0<=stock<=10 and ply>0 and ply%2==0 and re.fullmatch('[a-z0-9-]+',method))
    opts=after_choice(7,7,stock,2,'d6h')
    expected={t[1]:t[0] for _,t in opts}
    check(len(expected)==70 and decode(3,2)=='d6h')
    known={}
    key=f'7-7-{stock}-{ply}.{method}'
    path=Path(f'results/coverage-{key}.log')
    rows=path.read_text().splitlines()
    check(rows[0]==f'AUDIT 7x7 stock={stock} target=P2 turns={ply//2} sign=-1 total={len(expected)} prefix=3,')
    check(rows[-1]==f'COVERED {len(expected)}/{len(expected)} missing=')
    whole=Path(f'results/verify-{key}.log').read_text().strip()
    part=Path(f'results/branch-{key}.log').read_text().strip()
    result=re.fullmatch(fr'ACCEPT 7x7 stock={stock} target=P2 plies={ply} NO_WIN_WITHIN_BOUND records=(\d+)',whole)
    check(result,whole)
    records=int(result[1])
    check(part==f'ACCEPT_BRANCH 7x7 stock={stock} target=P2 turns_left={ply//2} NO_WIN_WITHIN_BOUND records={records-1} line=3')
    prev=0
    for line in rows[1:-1]:
        q=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(\d+)',line)
        check(q,line)
        k,idx,left,m=map(int,q.groups())
        check(k not in known and k in expected and 0<idx<records-1 and idx>=prev and left==len(expected)-len(known)-1)
        prev=idx
        reply=decode(m,2)
        replay(7,7,stock,1,['d6h',expected[k],reply],complete=False)
        known[k]=(reply,str(path),idx)
    check(known.keys()==expected.keys())
    print('7x7,',stock,'walls each. P1 opens d6h. Bound for P2 through ply',ply)
    print(whole)
    print('P2 replies',len(known),'of',len(expected),dict(Counter(v[0] for v in known.values())))
    for act in sorted({v[0] for v in known.values()}-{'b6h'}):
        print('P1 can use',act,'against',*(expected[k] for k in expected if known[k][0]==act))
    return [('d6h',v,*known[k]) for k,v in expected.items()]

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--csv',type=Path)
    p.add_argument('--stock',type=int,default=10)
    p.add_argument('--ply',type=int,default=36)
    p.add_argument('--method',default='chain')
    opt=p.parse_args()
    rows=table(opt.stock,opt.ply,opt.method)
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('opening P2 P1_response coverage_source record'.split());w.writerows(rows)
