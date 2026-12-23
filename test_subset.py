#!/usr/bin/env python3
"""Check backward extraction and fresh verification of chosen proof fragments."""
from argparse import ArgumentParser
import re
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

def check(ok,*args):
    if not ok: raise ValueError(*args)

def run(cmd,data=b'',want=0):
    p=sp.run(cmd,input=data,capture_output=True)
    check(p.returncode==want,cmd,p.returncode,want,p.stdout[:110],p.stderr[-300:])
    return p.stdout,p.stderr

def watch(data,opt,code):
    result,progress=run([args.verify,opt],data,code)
    if code==3:check(result.startswith(b'INCOMPLETE records='))
    else:check(result.startswith(b'ACCEPT'))
    return {int(i):int(s) for i,s in re.findall(rb'^COVER (\d+) records=(\d+)',progress,re.M)}

def test(folder,engine,p,full,line):
    cmd=[args.bin/engine,'7','7','2',str(p),*(['11']*2 if p==2 else ['10']*2)]
    cmd+='--bits 15 --slots 16 --order --local --shift --sibling --trim --exclude --bulk 1 --batch'.split()
    if engine=='streamwide':cmd+=['--trim-steps','--trim-routes']
    if p==2:cmd+=['--positive','--loop']
    if not full:cmd+=['--member','a1v','--member','c2' if line else 'c1','--member','a1h']
    if line:cmd+=['--line','d2','d6']
    code=0 if full else 3
    kind='--watch-win' if p==2 else '--watch-deny'
    raw,_=run(cmd+['--proof','-'] if not line else cmd[:-3]+['--proof','-']+cmd[-3:],want=code)
    all_moves=watch(raw,kind,code)
    check(len(all_moves)>=2,all_moves)
    marks=folder/'ids';index=folder/'index'
    chosen=sorted(all_moves,key=all_moves.get)[::2]
    selected=list(map(all_moves.get,chosen))
    marks.write_text('  '.join(map(str,selected+[selected[0]]))+'\n')
    mark=[args.bin/'reduce','mark-set',index,marks]
    copy=[args.bin/'reduce','copy-set',index]
    run(mark,raw)
    new,msg=run(copy,raw)
    check(len(new)<=len(raw) and new[-16:-8]==bytes(8))
    covered=watch(new,kind,3)
    check(set(chosen)<=set(covered)<=set(all_moves))
    run([args.verify],new,1)
    run([args.verify,kind],new[:-1],1)
    run([args.verify,kind],new+b'?',1)
    run([args.verify,kind],new[:-8]+bytes(8),1)
    run([args.verify,kind],new[:new.index(b'\n')+1]+bytes([0xff])*4+new[new.index(b'\n')+5:],1)
    run(mark,raw+b'!',1)
    current=index.read_bytes()
    for bad in [b'',current[:-1],current+b'?',bytes(8),current[:8]+bytes(len(current)-8)]:
        index.write_bytes(bad);run(copy,raw,1)
    for bad in ['', ' ', '0', '-1', '+1', '1.0', 'x','1 2b','1\n-2','99999999999','18446744073709551616','0x10', '1\x00']:
        marks.write_text(bad);run(mark,raw,1)
    if full:
        run([args.bin/'reduce','mark',index],raw)
        live,_=run([args.bin/'reduce','copy',index],raw)
        run([args.verify],live)
    else:
        run([args.bin/'reduce','mark',index],raw,1)
    print(engine,p,'full' if full else 'partial', 'd2 d6' if line else 'start',
          'wanted',len(chosen),'verified',len(covered),msg.decode().strip())
if __name__=='__main__':
    a=ArgumentParser(description=__doc__)
    a.add_argument('--bin',type=Path,default=Path('build'))
    a.add_argument('--verify',type=Path,default=Path('build/verify'))
    args=a.parse_args()
    with TemporaryDirectory() as tmp:
        for engine in ('stream','streamwide'):
            for p in (1,2):
                for full in (False,True):
                    for line in (False,True):test(Path(tmp),engine,p,full,line)
    print('PASS 16 extractions, 208 malformed record lists, 80 malformed indexes, 64 malformed outputs, 16 ordinary-root rejections')
