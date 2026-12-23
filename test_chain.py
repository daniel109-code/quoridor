#!/usr/bin/env python3
"""Compare the two verified 7x7 turn-36 denials with and without a sixth file closed."""
from argparse import ArgumentParser
from pathlib import Path
import re
from branches import inventory
from seven import check
from prevention import replies

def read(branch):
    key=branch.key
    path=Path(f'results/stream-{key}.log')
    total=0
    with path.open() as f:
        for line in f:
            if line.startswith('plies='):
                match=re.match(r'plies=34 refuted move=b6h t=-17 spend=9 nodes=(\d+) ',line)
                check(match and not total)
                total=int(match[1])
    check(total)
    row=branch.row()
    print(key,'visits',total,'checked records',row[-3])
    return total

def compare(reproduce,folder):
    a,b=[next(q for q in inventory if q.key=='7-7-10-36.f1h-'+s) for s in ('carry','chain')]
    c1,c2=a.command(folder),b.command(folder)
    i=c1.index('--hints')+1
    check(c1[:i]==c2[:i] and c1[i+1:]==c2[i+1:])
    old=Path(c1[i]).read_bytes()
    new=Path(c2[i]).read_bytes()
    check(new.startswith(old))
    extra=new[len(old):].decode().splitlines()
    # Normalized P2 starts on d1 and heads for rank 7. Wall 5 means
    # f6h in board notation. The root b6h hint is repeated unchanged.
    code=1+3+(45<<7)+(8<<14)+(8<<19)
    shape=0x80000000a
    rows=[]
    for i in [*range(-1,36),*range(64,100)]:
        h=shape|(1<<i if 0<=i<36 else 0)
        v=1<<(i-64) if i>=64 else 0
        rows.append(f'{h:x} {v:x} {code} 5')
    root='800000008 0 4871812 1'
    check(extra==rows+[root])
    check([x for x in old.decode().splitlines() if x.startswith('800000008 0 4871812 ')][-1]==root)
    print('Common prefix of',len(old.splitlines()),'move hints. Appended',len(rows),'f6h suggestions and the unchanged b6h opening choice.')
    if reproduce:
        for branch in (a,b):branch.run(folder)
    x,y=map(read,(a,b))
    print(f'Visit ratio {x/y:.2f} to one. Reduction {100*(1-y/x):.2f}%.')
    print('Both branches deny a P2 win through ply 36 after d6h f1h.')
    return x,y

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--replay',action='store_true',help='regenerate both search streams and verify their digests')
    p.add_argument('--folder',type=Path,default=Path('build'))
    opt=p.parse_args()
    compare(opt.replay,opt.folder)
