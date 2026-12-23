#!/usr/bin/env python3
"""Check reuse of complete ordinary proofs across legal opening orders on 7×7."""
from argparse import ArgumentParser
from pathlib import Path
import re
import struct
import subprocess as sp
from tempfile import TemporaryDirectory

def check(ok,*details):
    if not ok: raise RuntimeError(*details)

def solver(wide,line,*,p=2,k=2,d=10,win=True,extras=(),content=None,expected=0):
    exe=opts.bin/('streamwide' if wide else 'stream')
    cmd=[str(exe),'7','7',str(k),str(p),str(d),str(d),'--bits','14','--slots','8',
         '--order','--forward-hints','--local','--shift','--sibling','--trim',
         '--exclude','--bulk','1','--bounce','3','--colors','7','--rebut','15','--refuge','15','--fuse','3']
    if wide: cmd+=['--trim-steps','--trim-routes']
    if win: cmd+=['--positive','--loop','--escape','25000']
    cmd+=[*extras,'--stats','--proof','-']
    if line:cmd+=['--line',*line.split()]
    proc=sp.run(cmd,input=content,capture_output=True)
    log=proc.stderr.decode()
    check(proc.returncode==expected,(proc.returncode,expected),cmd,log[-600:])
    return proc.stdout,log

def verify(data,accepted=True):
    proc=sp.run([str(opts.verify)],input=data,capture_output=True)
    check((proc.returncode==0)==accepted,proc.returncode,proc.stdout,proc.stderr[-240:])
    if accepted:
        status=proc.stdout.decode().strip()
        check(status.startswith('ACCEPT'),status)
        return int(re.search(r'records=(\d+)',status)[1])

def small(wide,tmp):
    title='broad' if wide else 'single'
    proof,log=solver(wide,'d2 d6 d3 d5 c4h')
    nodes=int(re.search(r' nodes=(\d+)',log)[1])
    check(nodes>1)
    n=verify(proof)
    limited=['--limit','1']
    source=['--include-proof','-',*limited]
    for line in ['c4h d6 d2 d5 d3','d2 d6 c4h d5 d3','d4h d6 d2 d5 d3']:
        data,summary=solver(wide,line,extras=source,content=proof)
        check(' nodes=1 ' in summary and 'reused 1 prior claims' in summary,summary)
        check(verify(data)==n+1)
    # The wall across the center is missing. A legal deadline can also be too short.
    for line,d in [('a1h d6 d2 d5 d3',10),('c4h d6 d2 d5 d3',2)]:
        data,summary=solver(wide,line,d=d,extras=source,content=proof,expected=3)
        verify(data,False)
        check('imported ply ' not in summary,summary)
    # Merge two independent input files and use many intermediate conclusions too.
    a=tmp/'other.qb'
    a.write_bytes(solver(wide,'d2 d6 d3 d5 a1h')[0])
    count=verify(a.read_bytes())
    together,summary=solver(wide,'c4h d6 d2 d5 d3',
        extras=['--include-proof',str(a),'--include-weight','4',*source],content=proof)
    check(verify(together)>n+count and 'reused 1 prior claims' in summary)
    # Repeated input flags can also read a concatenation of proofs.
    pair=['--include-proof','-','--include-weight','4',*source]
    content=a.read_bytes()+proof
    joined,summary=solver(wide,'c4h d6 d2 d5 d3',extras=pair,content=content)
    check(joined==together and verify(joined)>n+count)
    for malformed in [proof,content[:-1],content+b'x',content+proof,a.read_bytes()[:-2]+proof]:
        solver(wide,'c4h d6 d2 d5 d3',extras=pair,content=malformed,expected=2)
    print(title,'multiple stdin imports equal file imports, five malformed combinations rejected')
    # Both signs may be reused, separately.
    lower,_=solver(wide,'',d=10,win=False)
    m=verify(lower)
    borrowed,summary=solver(wide,'',d=9,win=False,extras=source,content=lower)
    check(verify(borrowed)>=m and 'reused 1 prior claims' in summary,summary)
    # Truncate the stream, damage the header, or try a proof of the wrong sign.
    first=proof.index(b'\n')+1
    bad=[b'',proof[:first-1],proof[:first+20],proof[:-1],proof+b'!',lower,
         proof.replace(b'7 7 2',b'7 6 2',1),proof.replace(b'7 7 2',b'7 7 3',1),
         proof[:first]+struct.pack('<I',100)+proof[first+4:],proof[:-12]+bytes(4)+proof[-8:]]
    for sample in bad:
        solver(wide,'c4h d6 d2 d5 d3',extras=source,content=sample,expected=2)
    # The reader is not a game checker. The ordinary verifier must still reject a
    # syntactically valid imported claim involving an already finished pawn.
    badpawn=proof[:first+4]+bytes([42])+proof[first+5:]
    verify(badpawn,False)
    tainted,summary=solver(wide,'c4h d6 d2 d5 d3',extras=source,content=badpawn)
    verify(tainted,False)
    print(title,'base visit count',nodes,'records',n,'new visits per order 1, three orders verified')
    print(title,'multiple sources, smaller denial bound and two non-applicable claims checked,',
          len(bad),'malformed or incompatible inputs rejected and invalid game claim caught')

def large():
    proof='certificates/7-7-5-54.e5-d4.live.qb.zst'
    cmd=[str(opts.bin/'streamwide'),'7','7','5','2','24','24','--bits','14','--slots','8',
         '--positive','--include-proof','-','--limit','1','--stats','--proof','-','--line',
         'd2','d6','d3','d5','d2h','c5','d4']
    with sp.Popen(['zstd','-qdc',proof],stdout=sp.PIPE) as unzip:
        with sp.Popen(cmd,stdin=unzip.stdout,stdout=sp.PIPE,stderr=sp.PIPE) as search:
            unzip.stdout.close()
            result=sp.run([str(opts.verify)],stdin=search.stdout,capture_output=True)
            search.stdout.close()
            log=search.stderr.read().decode()
            check(search.wait()==unzip.wait()==result.returncode==0,result.stdout,log[-450:],result.stderr[-300:])
    check(' nodes=1 ' in log and 'reused 1 prior claims' in log,log)
    check('ACCEPT_BRANCH 7x7 stock=5 target=P2 turns_left=24 WIN records=6160770' in result.stdout.decode())
    print(result.stdout.decode().strip())
    print(next(line for line in log.splitlines() if line.startswith('plies=')))

if __name__=='__main__':
    args=ArgumentParser(description=__doc__)
    args.add_argument('--bin',type=Path,default=Path('build'))
    args.add_argument('--verify',type=Path,default=Path('build/verify'))
    args.add_argument('--large',action='store_true')
    args.add_argument('--wide-only',action='store_true')
    opts=args.parse_args()
    with TemporaryDirectory() as tmp:
        small(True,Path(tmp))
        if not opts.wide_only:small(False,Path(tmp))
    if opts.large:large()
    print('All checks passed.')
