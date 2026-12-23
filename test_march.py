#!/usr/bin/env python3
"""Compare defensive forward steps with the same search on two 7x7 positions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import re,subprocess as sp,argparse,hashlib
from branches import joint
from test_subset import check
from strategy_hints import encode
from replay import replay
from seven_order import Position

def samples(engine,checker,folder):
    opts=joint.replace('bits 19 --slots 176','bits 18 --slots 144').replace('miss 18','miss 17').split()
    opts+='--preempt 3 --sprint 4 --pool 15 --slack 2 --pace 120 --limit 15800000'.split()
    for block,reply,variant in [('f2h','d3h',['--march','3']),('e5h','e2h',['--march','3','--march-first','1','--march-gap','3'])]:
        line=['d6h','a6h','c6v','e7','f4h','c4v',block,'c1v']
        state=Position(stock=(10,10))
        for m in line:state=state.apply(m)
        check(state and not state.who)
        replay(7,7,10,1,line+[reply],complete=False)
        h,v=[sum(1<<(encode(w,2)&63) for w in state.walls if w[-1]==o) for o in 'hv']
        y,x=[encode(m,2)-128 for m in state.pawns]
        b,a=state.stock
        key=1+x+(y<<7)+(a<<14)+(b<<19)
        inputs=folder/'choice.hints'
        inputs.write_text(f'{h:x} {v:x} {key} {encode(reply,2)}\n')
        base=[engine,'7','7','10','2','15','15',*opts,'--hints',inputs]
        suffix=['--proof','-','--line',*line]
        code=','.join(str(encode(m,2)) for m in line)
        print('After',' '.join(line),'suggestion',reply,flush=True)
        for args in [[],variant]:
            r=sp.run(base+args+suffix,capture_output=True)
            out=r.stderr.decode()
            check(r.returncode in (0,3),out[-300:])
            msg=re.search(r'^plies=30 (.*?) nodes=(\d+) ',out,re.M)
            check(msg is not None,out[-300:])
            print(' '.join(args) or 'Baseline',msg[1],msg[2],'visits',flush=True)
            if r.returncode==3:
                check(not args and msg[1]=='UNKNOWN')
                continue
            check(args and msg[1].startswith('refuted'))
            status=sp.run([checker],input=r.stdout,capture_output=True)
            expected=rf'ACCEPT_BRANCH 7x7 stock=10 target=P2 turns_left=15 NO_WIN_WITHIN_BOUND records=(\d+) line={code}'
            checked=re.fullmatch(expected,status.stdout.decode().strip())
            check(checked and status.returncode==0,status.stderr[-300:])
            hits=re.search(r'forward defense (\d+)/(\d+)',out)
            check(hits and 0<int(hits[1])<=int(hits[2]))
            print('Verified',checked[1],'claims.',hits[0],'SHA256',hashlib.sha256(r.stdout).hexdigest(),flush=True)
        for invalid in [['--march','31'],['--march','-1'],['--march','3','--march-first','0'],['--march','3','--march-gap','121'],['--march','1','--march-last','32'],['--march','1','--march-first','8','--march-last','7']]:
            r=sp.run(base+invalid+suffix,capture_output=True)
            check(r.returncode==2 and not r.stdout,invalid)
    print('Twelve invalid options rejected.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine',type=Path,default=Path('build/stream'))
    p.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    opt=p.parse_args()
    with TemporaryDirectory() as d:samples(opt.engine,opt.verify,Path(d))
