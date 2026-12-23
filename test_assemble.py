#!/usr/bin/env python3
"""Rebuild full 7x7 proofs using two incomplete tapes, then corrupt them."""
from tempfile import TemporaryDirectory
from pathlib import Path
from argparse import ArgumentParser
import re,subprocess as sp
from test_subset import run,check
from combine_proofs import Assembly
from seven_order import Position,reflected
from seven import decode

def reject(cmd,data):
    r=sp.run(cmd,input=data,capture_output=True)
    check(r.returncode>0,cmd,r.returncode)

def test(root,tools,checker,side,engine,prefix):
    win=side==2
    deadline=22 if win else 19
    script=Assembly(2,side,win,deadline,prefix)
    d=script.left(prefix)
    pos=Position(stock=(2,2))
    for m in prefix:pos=pos.apply(m)
    replies=dict(pos.legal())
    names=sorted(m for m in replies if m<=reflected(m))
    base=[tools/engine,'7','7','2',str(side),str(d),str(d),*'--bits 14 --slots 16 --order --local --shift --sibling --trim --exclude --bulk 1 --batch'.split()]
    if engine=='streamwide':base+=['--trim-steps','--trim-routes']
    if win:base+=['--positive','--loop']
    data=bytearray()
    for part in (names[::2],names[1::2]):
        cmd=base.copy()
        for m in part:cmd+=['--member',m]
        cmd+=['--proof','-']
        if prefix:cmd+=['--line',*prefix]
        raw,_=run(cmd,want=3)
        verdict,notes=run([checker,'--watch-win' if win else '--watch-deny'],raw,want=3)
        check(verdict.startswith(b'INCOMPLETE'))
        known={decode(int(i),side):int(n) for i,n in re.findall(rb'^COVER (\d+) records=(\d+) ',notes,re.M)}
        check(set(part)<=set(known),part,known.keys())
        for flip in (False,True):
            pins={reflected(m) if flip else m:known[m] for m in part if not flip or m!=reflected(m)}
            script.load(pins,flip)
            data.extend(raw)
    check(script.used==set(replies))
    script.node('opening',prefix,{k:k for k in replies})
    path=root/'steps'
    script.write(path,'opening')
    task=[tools/'assemble',path]
    blob,summary=run(task,data)
    result,_=run([checker],blob)
    check(result.startswith(b'ACCEPT_BRANCH ' if prefix else b'ACCEPT '))
    check((b'NO_WIN_WITHIN_BOUND' in result)==(not win))
    print(engine,prefix,len(replies),'replies',summary.decode().strip(),result.decode().strip())
    reject(task,data[:-1]);reject(task,data+b'!')
    text=path.read_text()
    path.write_text(text.replace('root opening','root missing'))
    reject(task,data)
    path.write_text(text.replace('mirror ','load '))
    wrong,_=run(task,data)
    reject([checker],wrong)
    path.write_text(text.replace('root opening','root '+names[0]))
    wrong,_=run(task,data)
    reject([checker],wrong)
    v=text.splitlines()
    words=v[-2].split()
    # One missing link may be redundant, since another claim can
    # cover several alternatives. This node has no terminal moves.
    words[13]='0';words=words[:14]
    v[-2]=' '.join(words)
    path.write_text('\n'.join(v)+'\n')
    wrong,_=run(task,data)
    reject([checker],wrong)

def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument('--bin',type=Path,default=Path('build'))
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    opt=arg.parse_args()
    with TemporaryDirectory() as work:
        for engine in ('stream','streamwide'):
            for side in (1,2):
                for prefix in ((),('d2','d6')):
                    test(Path(work),opt.bin,opt.verify,side,engine,prefix)
    print('Eight complete proofs. 48 invalid assemblies rejected.')
if __name__=='__main__':main()
