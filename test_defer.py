#!/usr/bin/env python3
"""Exercise delayed proof publication and check every resulting tape."""
from argparse import ArgumentParser
from pathlib import Path
import tempfile, re
from test_subset import run,check
from strategy_hints import encode
from seven_order import Position

def verdict(checker,raw,mode,code):
    receipt,log=run([checker,*mode],raw,code)
    if code==0:check(receipt.startswith(b'ACCEPT'))
    else:check(receipt.startswith(b'INCOMPLETE'))
    witnesses={int(i) for i in re.findall(rb'^(?:COVER|FOUND) (\d+) records=',log,re.M)}
    return witnesses,int(re.search(rb'records=(\d+)',receipt)[1])

def cases(engine,checker,folder):
    first=folder/'first.qb'
    ql=folder/'query.ql'
    base=[engine,'7','7','2','2','11','11','--bits','13','--slots','16','--order','--local','--shift','--sibling','--trim','--exclude','--proof','-','--positive','--loop']
    watch=['--watch-win']
    def do(title,cmd,mode,code=0,large=False):
        reference,log=run(cmd,want=code)
        ref,n=verdict(checker,reference,mode,code)
        rows=[n]
        for mib in ([1,8,64] if large else [1,6]):
            data,stats=run(cmd[:7]+['--defer-mib',str(mib)]+cmd[7:],want=code)
            got,n1=verdict(checker,data,mode,code)
            check(n1<=n and got==ref,title,mib,got^ref,n,n1)
            rows.append(n1)
            if '--first-out' in cmd:
                verdict(checker,first.read_bytes(),[],0)
            if code==0:run([checker],data[:-1],1)
            else:run([checker],data,1)
        if large:check(len(reference)>2**20,title,len(reference))
        print(engine,title,len(ref),'answers. Counts',rows,flush=True)
        return data
    do('positive',base+['--batch','--prefer','d2','--first-out',first],watch)
    do('fold',base+['--batch','--warm','8','--fold'],watch)
    do('subset',base+['--batch','--member','c1','--member','c5h','--fold'],watch,3)
    raw=do('advice',base+['--line','d2'],[])
    prior=folder/'prior.qb';prior.write_bytes(raw)
    do('import',base+['--batch','--include-proof',prior,'--fold'],watch)
    neg=base[:-2].copy();neg[4:7]=['1','10','10']
    do('negative',neg+['--batch','--prefer','d2'],['--watch-deny'])
    for attacker,side in [(base,2),(neg,1)]:
        histories=[[m] for m,s in Position(stock=(2,2)).legal()]
        histories+=['d2 d6 d3 d5 c2h'.split(),['d2','d6','d3'],['c1'],['c1']]
        with ql.open('w') as f:
            print('QL1 7 7 2',side,1 if side==2 else -1,len(histories),file=f)
            for path in histories:
                print(int(attacker[5])-(len(path)+int(side==1))//2,len(path),*(encode(m,side) for m in path),file=f)
        for fs in ([],['--scatter'],['--prime','4']):
            do('list'+str(side)+str(fs),attacker+['--positions',ql,*fs],['--lookup',ql],3)
    hard=base.copy();hard[3:7]=['3','2','15','15']
    hard+=['--batch','--member','d2','--member','c1h','--member','c2v','--limit','190000','--warm','8']
    do('wrap',hard,watch,3,True)
    hard=hard[:hard.index('--batch')]+['--batch','--member','a1v','--member','d4','--member','c1h','--member','d2h','--member','c2h','--limit','525000','--warm','8','--line','d2','d6','d3','d5']
    mixed=do('mixed',hard,watch,3,True)
    check(verdict(checker,mixed,watch,3)[0])
    for args in ([],['0'],['-1'],['1x'],['1025'],['99999999999'],['1','--defer-mib','1']):
        run([*base,'--defer-mib',*args],want=2)
    print(engine,'rejected 7 bad arguments',flush=True)

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--engines',nargs='+',type=Path,default=[Path('build/streamwide'),Path('build/stream')])
    p.add_argument('--verify',type=Path,default=Path('build/verify'))
    o=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        for engine in o.engines:cases(engine,o.verify,Path(td))
