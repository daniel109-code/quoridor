#!/usr/bin/env python3
"""Compare looking up many positions with audits of each ordinary opening."""
from argparse import ArgumentParser
import re
from pathlib import Path
import tempfile
from test_subset import check,run


def verify_case(opt,file,engine,p,full,line):
    verify=opt.verify or opt.bin/'verify'
    cmd=[opt.bin/engine,'7','7','2',str(p),*(['11']*2 if p==2 else ['10']*2)]
    cmd+='--bits 15 --slots 16 --order --local --shift --sibling --trim --exclude --bulk 1 --batch'.split()
    if engine=='streamwide':cmd+=['--trim-steps','--trim-routes']
    if p==2:cmd+=['--positive','--loop']
    if not full:cmd+=['--member','a1v','--member','c2' if line else 'c1','--member','a1h']
    cmd+=['--proof','-']
    if line:cmd+=['--line','d2','d6']
    code=0 if full else 3
    kind='--watch-win' if p==2 else '--watch-deny'
    raw,_=run(cmd,want=code)
    orig,audit=run([opt.reference,kind],raw,code)
    covered={int(a):(int(i),int(m)) for a,i,m in re.findall(rb'^COVER (\d+) records=(\d+) remaining=\d+ reply=(-?\d+)',audit,re.M)}
    check(len(covered)>=2)
    prefix=([138,166] if p==1 else [166,138]) if line else []
    sign=1 if p==2 else -1
    d=11 if p==2 else 9
    plys=[(d,prefix+[a]) for a in sorted(covered)]
    if full:plys.append((d+(p==1),prefix))
    header=f'QL1 7 7 2 {p} {sign} {len(plys)}\n'
    def query(dd,seq):return ' '.join(map(str,(dd,len(seq),*seq)))+'\n'
    payload=''.join(query(*test) for test in plys)
    file.write_text(header+payload)
    look=[verify,'--lookup',file]
    out,obs=run(look,raw,code)
    check(orig==out)
    found={int(i):(int(c),int(t),int(m)) for i,c,t,m in re.findall(rb'^FOUND (\d+) records=(\d+) bound=(-?\d+) reply=(-?\d+)',obs,re.M)}
    check(len(found)==len(plys) and obs.endswith(f'MATCHED {len(plys)}/{len(plys)}\n'.encode()))
    for i,a in enumerate(sorted(covered)):
        count,bound,move=found[i]
        check((count,move)==covered[a] and 0<bound*sign and bound<=d*sign)
    for invalid in [raw[:-1],raw+b'0',raw[:raw.index(b'\n')+1]+bytes([255])*4+raw[raw.index(b'\n')+5:]]:
        run(look,invalid,1)
    if full:
        file.write_text(f'QL1 7 7 2 {p} {-sign} 1\n'+query(d,prefix))
        msg,neg=run(look,raw)
        check(msg==orig and b'MATCHED 0/1' in neg,neg)
    base=f'QL1 7 7 2 {p} {sign} 1\n'
    for bad in ['',header,base+'0 0',base+'121 0',base+'1 -1',base+'1 1 36',base+'1 2 0 64',
                base+'1 2 0 1',base+'1 5 0 6 12 18 24',base+'1 1 131',base+'1 1 204',
                base+'1 0?',base.replace('7 7','6 7')+'1 0',base.replace('7 2','7 1')+'1 0',
                base+'1 0\x00',base.replace('QL1','QL2')+'1 0']:
        file.write_text(bad)
        run(look,raw,1)
    print(engine,p,'full' if full else 'partial', 'd2 d6' if line else 'start',
          len(covered),'move matches',len(found),'total',flush=True)
    return len(covered)


if __name__=='__main__':
    a=ArgumentParser(description=__doc__)
    a.add_argument('--bin',type=Path,default=Path('build'))
    a.add_argument('--verify',type=Path)
    a.add_argument('--reference',type=Path,default=Path('build/verify'))
    args=a.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        n=sum(verify_case(args,Path(tmp)/'lookup',engine,p,full,line)
              for engine in ('stream','streamwide') for p in (1,2)
              for full in (False,True) for line in (False,True))
    print('PASS 16 tapes and',n,'matches. Rejected 256 malformed requests and 48 corrupt tapes.')
