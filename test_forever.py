#!/usr/bin/env python3
"""Exercise infinite defenses against finite graph solutions and damaged evidence."""
from pathlib import Path
import subprocess as sp
from argparse import ArgumentParser
import struct
from validate import solve

def check(val,*details):
    if not val:raise ValueError(details)
def record(t=-120,move=-110,links=(),**kwargs):
    # One claim for the 3×3 empty starting position, P1 is the target.
    row=dict(slot=1,x=1,y=7,turn=1,t=t,r=0,c=0,move=move,h=0,v=0,oh=15,ov=15)
    row.update(kwargs)
    return (struct.pack('<IBBBbBBh4Q',*row.values())+bytes(11)+bytes([len(links)])+
            b''.join(struct.pack('<BI',m,k) for m,k in links)+bytes([0]))
def manual(*rows):
    return b'QP12 3 3 0 1 120 0\n'+b''.join(rows)+struct.pack('<IIQ',0,len(rows),len(rows))
def make(engine,w,h,k,who,path=(),limit=5000000):
    args=[engine,*map(str,(w,h,k,who,85,85)),
          '--bits','15','--slots','16','--order','--forward-hints','--local',
          '--shift','--sibling','--trim','--exclude','--bulk','1','--trim-steps','--trim-routes',
          '--bounce','3','--colors','7','--rebut','15','--refuge','15','--fuse','3',
          '--loop','--proof','-','--limit',str(limit)]
    if path:args+=['--line',*path]
    result=sp.run(args,capture_output=True)
    check(result.returncode in (0,3) and b'UNKNOWN' not in result.stderr,w,h,k,who,path,result.stderr[-700:])
    return result.returncode,result.stdout
def examine(verify,data,ok):
    proc=sp.run([verify],input=data,capture_output=True)
    if ok:
        check(proc.returncode==0 and proc.stdout.startswith(b'ACCEPT_DEFENSE ') and
              b' NEVER_FORCED ' in proc.stdout and b' left=0 finite=0' in proc.stderr,proc.stdout,proc.stderr)
    else:
        check(proc.returncode==1 and b'ACCEPT' not in proc.stdout,proc.returncode,proc.stdout,proc.stderr)
    return proc
def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--engine',type=Path,default=Path('build/forever'))
    parser.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    parser.add_argument('--full',action='store_true')
    opt=parser.parse_args()
    bad=[
        manual(record()), # Circular assertion without a real step
        manual(record(),record(move=-2,slot=2,links=[(255,1)])), # A mirror is not a step
        manual(record(),record(move=-2,slot=2,links=[(255,1)]),record(move=-2,slot=3,links=[(255,2)])),
        manual(record(t=-1,move=-1)), # A genuine short deadline is insufficient
        manual(record(t=-1)),manual(record(oh=0)),manual(record(h=3,oh=12)),
        manual(record(c=1)),manual(record(x=7)),manual(record(t=1)),
        manual(record(),record(slot=2,links=[(128,1)])),
        manual(record()).replace(b'120',b'119'),
        manual(record(links=[(1,1)])),
        manual(record()).replace(b'QP12',b'QP7'),
    ]
    nbad=0
    for data in bad:examine(opt.verify,data,False);nbad+=1
    print('Rejected',nbad,'invalid or unclosed hypotheses, including pure reflections.',flush=True)
    tiny=[(3,3,k) for k in range(3)]+[(3,4,1),(4,3,1)]
    if opt.full:tiny+=[(3,4,2),(4,3,2),(4,4,1),(5,3,1)]
    expected=checked=nodes=losers=0
    for w,h,k in tiny:
        children,_,first,status,_,_=solve(w,h,k,k)
        nodes+=len(children)
        for path,index in [((),0)]+[((s,),j) for s,j in first.items()]:
            t=children[index][4]
            actual=0 if not status[index] else (1+t if status[index]>0 else 2-t)
            for who in [1,2]:
                rc,data=make(opt.engine,w,h,k,who,path)
                check((who==actual)==(rc==3),w,h,k,path,who,actual,rc)
                examine(opt.verify,data,not rc);checked+=1
                if rc:losers+=1;continue
                expected+=1
                for broken in [data[:-1],data+b'x',data.replace(b' 120 ',b' 118 ',1)]:
                    examine(opt.verify,broken,False);nbad+=1
    print(len(tiny),'complete Python graphs with',nodes,'states.',checked,'queries,',expected,'defenses,',
          losers,'winning targets.',nbad,'damaged or circular proofs rejected.',flush=True)
    if opt.full:
        # A known draw verified by both tablebase implementations for the article.
        rows=Path('results/8-3-3.txt').read_text().splitlines()
        check(rows[1]=='root D -1' and rows[2]=='d1 D -1')
        for path in ((),('d1',)):
            for who in (1,2):
                rc,data=make(opt.engine,8,3,3,who,path,15000000)
                check(rc==0,'draw',path,who)
                result=examine(opt.verify,data,True)
                print(path,who,result.stdout.decode().strip(),result.stderr.decode().strip(),flush=True)
if __name__=='__main__':main()
