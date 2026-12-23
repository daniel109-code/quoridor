#!/usr/bin/env python3
"""Compare bounded repetition proofs with exact game graphs and reject unclosed dependencies."""
import tempfile,subprocess as sp,struct,re
from argparse import ArgumentParser
from pathlib import Path
from validate import solve
from test_forever import record,manual,check

def verify(bin,data,ok):
    p=sp.run([bin],input=data,capture_output=True)
    if ok:
        check(p.returncode==0 and b' NO_WIN_WITHIN_BOUND ' in p.stdout and b' left=0 ' in p.stderr,p.stdout,p.stderr)
    else:check(p.returncode==1 and not p.stdout,p.returncode,p.stdout,p.stderr)
    return p

def args(engine,w,h,k,who,d):
    return [engine,*map(str,(w,h,k,who,d,d)),*'--bits 14 --slots 16 --order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --loop --proof - --limit 5000000'.split()]

def run(opt):
    def make(*parts):return manual(*parts).replace(b'QP12',b'QP13').replace(b' 120 ',b' 2 ',1)
    bad=[
        make(record()),
        make(record(),record(move=-2,slot=2,links=[(255,1)])),
        make(record(),record(move=-2,slot=2,links=[(255,1)]),record(move=-2,slot=3,links=[(255,2)])),
        make(record(t=-1,move=-1)),make(record(t=-1)),make(record(oh=0)),make(record(h=3,oh=12)),
        make(record(c=1)),make(record(x=7)),make(record(t=1)),make(record(),record(slot=2,links=[(128,1)])),
        make(record(links=[(1,1)])),make(record()).replace(b'QP13',b'QP7'),
    ]
    nbad=0
    for data in bad:verify(opt.verify,data,False);nbad+=1
    print('Rejected',nbad,'unclosed, invalid and reflected hypotheses.',flush=True)
    # A conditional reply cannot be used to answer an external request,
    # even with a partial trailer. Neither can its horizontal reflection.
    with tempfile.TemporaryDirectory() as work:
        q=Path(work)/'query'
        q.write_text('QL1 3 3 0 1 -1 1\n2 0\n')
        for data in bad[:3]:
            p=sp.run([opt.verify,'--lookup',q],input=data[:-12]+bytes(4)+data[-8:],capture_output=True)
            check(p.returncode==3 and b'MATCHED 0/1' in p.stderr,p.stdout,p.stderr)
        q.write_text('QL1 3 3 0 1 -1 1\n1 0\n')
        p=sp.run([opt.engine,*args(opt.engine,3,3,0,1,1)[1:],'--scatter','--positions',q],capture_output=True)
        check(p.returncode==3,p.stderr)
        r=sp.run([opt.verify,'--lookup',q],input=p.stdout,capture_output=True)
        check(r.returncode==3 and b'MATCHED 1/1' in r.stderr,r.stdout,r.stderr)
        print('Three conditional records hidden. One independent answer recovered.',flush=True)
    cases=[(3,3,k) for k in range(3)]+[(3,4,1),(4,3,1)]
    if opt.full:cases+=[(3,4,2),(4,3,2),(4,4,1),(5,3,1)]
    nodes=checked=defenses=opened=with_cycles=batch=0
    for w,h,k in cases:
        children,_,first,status,dist,_=solve(w,h,k,k)
        nodes+=len(children)
        for path,index in [((),0)]+[((s,),j) for s,j in first.items()]:
            t=children[index][4]
            actual=0 if not status[index] else (1+t if status[index]>0 else 2-t)
            turns=(dist[index]+1)//2 if actual else 7
            for who in [1,2]:
                deadlines={max(1,turns-1),turns}
                if opt.full:deadlines.add(12)
                for d in sorted(deadlines):
                    intended=not(who==actual and d>=turns)
                    cmd=args(opt.engine,w,h,k,who,d)
                    if path:cmd+=['--line',*path]
                    r=sp.run(cmd,capture_output=True)
                    check(r.returncode==(0 if intended else 3) and b'UNKNOWN' not in r.stderr,
                          w,h,k,who,path,d,actual,dist[index],r.stderr[-500:])
                    data=r.stdout
                    check(data.startswith(b'QP13 '))
                    p=verify(opt.verify,data,intended);checked+=1
                    if not intended:continue
                    defenses+=1
                    size=int(re.search(rb'assumptions=(\d+)',p.stderr)[1])
                    opened+=size;with_cycles+=int(size>0)
                    for broken in [data[:-1],data+b'x']:
                        verify(opt.verify,broken,False);nbad+=1
                    if actual==who and d==turns-1:
                        h1,tape=data.split(b'\n',1)
                        fields=h1.split();fields[5]=str(turns).encode()
                        verify(opt.verify,b' '.join(fields)+b'\n'+tape,False);nbad+=1
                        fields[0]=b'QP12';fields[5]=b'120'
                        verify(opt.verify,b' '.join(fields)+b'\n'+tape,False);nbad+=1
                    if not path and who==1 and d>=2 and h>=4:
                        r=sp.run(cmd+['--batch','--warm','12']+(['--fold'] if w%2 else []),capture_output=True)
                        check(r.returncode==0,r.stderr[-420:])
                        verify(opt.verify,r.stdout,True)
                        p=sp.run([opt.verify,'--watch-deny'],input=r.stdout,capture_output=True)
                        check(p.returncode==0 and b'COVERED' in p.stderr,p.stderr)
                        batch+=1
    print(len(cases),'graphs',nodes,'states.',checked,'queries,',defenses,'verified defenses.',with_cycles,
          'with repetitions,',opened,'assumptions opened.',batch,'full batches.',nbad,'bad streams rejected.',flush=True)
    check(with_cycles and batch)
if __name__=='__main__':
    a=ArgumentParser(description=__doc__)
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    a.add_argument('--engine',type=Path,default=Path('build/cyclic'))
    a.add_argument('--full',action='store_true')
    run(a.parse_args())
