#!/usr/bin/env python3
"""Check shared-cache subgame search with the ordinary lookup checker."""
from argparse import ArgumentParser
from tempfile import TemporaryDirectory
from pathlib import Path
import re, subprocess as sp
from seven import decode,check
from test_subset import run

def action_id(move,side):
    return next(i for i in [*range(36),*range(64,100),*range(128,177)] if decode(i,side)==move)

def case(opt,folder,side):
    positive=side==2
    sign=1 if positive else -1
    d=11 if positive else 10
    files=folder/'queries'
    header=f'QL1 7 7 2 {side} {sign} '
    table=[]
    def row(remaining,moves):
        return ' '.join(map(str,[remaining,len(moves),*(action_id(j,side) for j in moves)]))+'\n'
    examples=[p.split() for p in ['d2','c1','e1','c1h','d1h','c6h','d6h','a1v','e4h','d2 d6 a2h','c1 d6 c2','d2 d6 d3','d2 d6 a2h d5','c1 d6 c2 d5','d2 d6 d3 d5','d2 d6 a2h d5 c2h','d2 d6 b1h d5 d3','d2 d6 c1v d5 c2h','c4v','a1h']]
    examples+=['d2 d6 d3 d5 c2h'.split(),'d2 d6 d3 d5 c5v'.split(),'c1 d6 a1h d5'.split(),'a1v d6 d2'.split()]
    check(len(set(map(tuple,examples)))==len(examples))
    for seq in examples:
        turn=d-((len(seq)+int(not positive))//2)
        table.append(row(turn,seq))
    prefix=header+str(len(table))+'\n'
    files.write_text(prefix+''.join(table))
    base=[opt.engine,'7','7','2',str(side),str(d),str(d),*'--bits 14 --slots 16 --order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --trim-steps --trim-routes'.split()]
    if positive:base+=['--positive','--loop']
    base+=['--proof','-']
    combined=base+['--positions',files]
    data,log=run(combined,want=3)
    decisions=re.findall(rb'^QUESTION (\d+) (solved|open) t=(-?\d+) cost=(\d+) nodes=(\d+) records=',log,re.M)
    check(len(decisions)==len(table))
    out,report=run([opt.check,'--lookup',files],data,3)
    check(out.startswith(b'INCOMPLETE records='))
    got={int(i) for i in re.findall(rb'^FOUND (\d+) records=',report,re.M)}
    check(len(got)>8,report[-200:])
    single=0
    for m,seq in enumerate(examples):
        t=int(table[m].split()[0])
        cmd=[*base[:5],str(t),str(t),*base[7:],'--stats','--line',*seq]
        result=sp.run(cmd,capture_output=True)
        match=re.search(rb'plies=\d+ (PROVEN|refuted) .*?nodes=(\d+)',result.stderr)
        check(match,seq,result.returncode,result.stderr[-220:])
        solved=(match[1]==b'PROVEN')==positive
        check(solved==(m in got)==(decisions[m][1]==b'solved'),m,seq,match[0],decisions[m])
        single+=int(match[2])
    # Check opposite winners at the identical one-turn horizon and
    # a duplicate request. One side is about to win in each example.
    r1='d2 e7 d3 f7 d4 g7 d5 f7 d6 g7'.split()
    r2='e1 d6 f1 d5 g1 d4 f1 d3 g1 d2 f1'.split()
    files.write_text(header+'3\n'+row(1,r1)+row(1,r2)+row(1,r2))
    for flags in ([],['--scatter'],['--prime','2']):
        raw,_=run(combined+flags,want=3)
        _,obs=run([opt.check,'--lookup',files],raw,3)
        hits={int(i) for i in re.findall(rb'^FOUND (\d+) records=',obs,re.M)}
        check(hits=={1,2},obs[-150:])
    files.write_text(prefix+''.join(table))
    cost=int(decisions[-1][-1])
    for flags in [['--scatter'],['--prime','3'],['--prime','6']]:
        joint,shared=run(combined+flags,want=3)
        out2,report2=run([opt.check,'--lookup',files],joint,3)
        check(out2.startswith(b'INCOMPLETE records='))
        covered={int(i) for i in re.findall(rb'^FOUND (\d+) records=',report2,re.M)}
        check(covered==got,flags,covered^got)
        print(' '.join(flags),re.findall(rb'^POSITIONS .*',shared,re.M)[0].decode(),flush=True)

    print('Target P'+str(side),'matches',len(got),'of',len(table),'Separate visits',single,'Shared visits',cost,flush=True)
    # A partial tape can never be accepted as proof of the whole game.
    run([opt.check],data,1)
    run([opt.check,'--lookup',files],data[:-1],1)
    data2,log2=run(combined+['--limit','1'],want=3)
    msg,found2=run([opt.check,'--lookup',files],data2,3)
    check(msg.startswith(b'INCOMPLETE records=') and len(re.findall(rb'^FOUND ',found2,re.M))<len(table))
    first=header+'1\n'
    for bad in ['',first,first+'-1 0',first+'121 0',first+'1 1 36',first+'1 1 181',first+'1 2 0 64',first+'1 2 0 1',
                first+'1 5 0 6 12 18 24',first+'1 0!',first+'1 1 131',first.replace('QL1','QL2')+'1 0',
                first.replace('7 7','6 7')+'1 0',first.replace(' 2 ',' 1 ',1)+'1 0',f'QL1 7 7 2 {side} {-sign} 1\n1 0']:
        files.write_text(bad)
        run(combined,want=2)
    return len(table),single,cost

if __name__=='__main__':
    a=ArgumentParser(description=__doc__)
    a.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    a.add_argument('--check',type=Path,default=Path('build/verifyboth'))
    opt=a.parse_args()
    with TemporaryDirectory() as tmp:
        scores=[case(opt,Path(tmp),i) for i in (1,2)]
    n,u,v=map(sum,zip(*scores))
    print('PASS',n,'individual comparisons,',u,'to',v,'visits. Rejected 30 invalid lists, 2 truncated tapes and 2 incomplete root claims.')
