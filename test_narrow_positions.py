#!/usr/bin/env python3
"""Exercise restricted defense on mixed pawn positions and inspect every answer."""
from pathlib import Path
from types import SimpleNamespace
import argparse,contextlib,io,tempfile,subprocess as sp
from first_reuse import read_transcript,requests
from replay_set import make_cmd,run
from seven_order import check,play
from test_subset import run as invoke

def test(engine,verifier,folder):
    rows=[]
    for base,moves in [('d6h d4v c3h a2v a3h','a4h a5v a6h c6v d5h'),
                       ('d6h c3v c6v a1h d3h','c1v d4v f3v f5h'),
                       ('d2 d6 d3 d5 c2h','c5 e5 d4'),
                       ('c1 d6 c2 d5 a1h','c5 e5 d4'),
                       ('e1 d6 e2 d5 a1h','c5 e5 d4')]:
        rows.extend(tuple([*base.split(),move]) for move in moves.split())
    pawns={play(s,stock=10).pawns[0] for s in rows}
    check(len(pawns)==4)
    source=folder/'queries.lines'
    source.write_text(''.join(' '.join(t)+'\n' for t in rows))
    query=folder/'games.ql'
    records=0
    for defense in ('direct','reply'):
        for d in (22,38):
            keys=dict(target=d,sign=-1,limit=18600,bits=15,slots=24,fence=0,stock=10,defense=defense,prime=3,defer_mib=2)
            opt=SimpleNamespace(input=source,engine=engine,verify=verifier,hints=None,**keys)
            dest=folder/(defense+str(d))
            with contextlib.redirect_stdout(io.StringIO()):
                found,n=run(opt,dest,save=True)
                recalled,m=run(opt,dest)
            check(found==recalled and n==m and n>0 and found)
            if d==22:check(len({play(k,stock=10).pawns[0] for k,*_ in found})>=3)
            requests(query,rows,d,sign=-1,stock=10)
            cmd=make_cmd(engine,keys,query,None)
            proof,_=invoke(cmd,want=3)
            result,text=invoke([verifier,'--lookup',query],proof,want=3)
            check(result==f'INCOMPLETE records={n}\n'.encode() and text==(dest/'matches.log').read_bytes())
            for damaged in [proof[:-3],b'BAD'+proof[3:],proof+b'x']:
                p=sp.run([verifier,'--lookup',query],input=damaged,capture_output=True)
                check(p.returncode not in (0,3) and b'ACCEPT' not in p.stdout)
            print(defense,d,'found',len(found),'of',len(rows),'in',n,'records')
            records+=n
    for bad in [dict(defense='unknown'),dict(fence=13),dict(sign=1),dict(cycles=True),dict(defense=None)]:
        try:make_cmd(engine,{**keys,**bad},query,None)
        except ValueError:pass
        else:raise ValueError(bad)
    args=[engine,'7','7','10','2','19','19','--narrow','16','--bits','14','--slots','8','--positions',query,'--proof','-']
    for flags in [[],['--pivot','--positive'],['--pivot','--loop']]:
        p=sp.run(args+flags,capture_output=True)
        check(p.returncode not in (0,3),flags,p.returncode)
    print('PASS',len(pawns),'defender squares,',records,'claims, 12 damaged proofs and 8 invalid options rejected.')

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--engine',type=Path,default=Path('build/seven/stream'))
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    opt=a.parse_args()
    with tempfile.TemporaryDirectory() as work:test(opt.engine,opt.verify,Path(work))
