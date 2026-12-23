#!/usr/bin/env python3
"""Compare imported records byte for byte across both 7x7 builds."""
from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace
import hashlib
import test_import as t

def trial(root,verify,wide,positive,defer):
    t.opts=SimpleNamespace(bin=root,verify=verify)
    source='d2 d6 d3 d5 c4h' if positive else 'd2 d6 d3 d5'
    dest='d2 d6 d3 d5 a1h' if positive else ''
    d=10 if positive else 8
    prior,_=t.solver(wide,source,d=d,win=positive)
    count=t.verify(prior)
    extra=['--include-proof','-']
    if defer:extra.extend(['--defer-mib',str(defer)])
    proof,text=t.solver(wide,dest,d=d,win=positive,extras=extra,content=prior)
    t.check('included ' in text and t.verify(proof)>0)
    return prior,proof,count

def main():
    arg=ArgumentParser(description=__doc__)
    arg.add_argument('--bin',type=Path,default=Path('build'))
    arg.add_argument('--seven',type=Path,default=Path('build/seven'))
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    opt=arg.parse_args()
    for wide in (True,False):
        for positive in (True,False):
            for defer in (0,1):
                a,proof,n=trial(opt.seven,opt.verify,wide,positive,defer)
                b,other,_=trial(opt.bin,opt.verify,wide,positive,defer)
                t.check(a==b,'different sources')
                t.check(proof==other,'different slot numbering',wide,positive,defer)
                print('wide',wide,'win',positive,'buffer',defer,'prior records',n,
                      'sha256',hashlib.sha256(proof).hexdigest())
    print('All eight pairs of imported proofs are identical. Each source and result passed the checker.')

if __name__=='__main__':main()
