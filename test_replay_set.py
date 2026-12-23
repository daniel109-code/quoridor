#!/usr/bin/env python3
"""Check reduced hint runs, both players, both signs and tampered recipes."""
from pathlib import Path
from types import SimpleNamespace
import contextlib,subprocess as sp,io,argparse,json,tempfile
from replay_set import run
from seven import check
from rush import trial

def test(engine,verifier,folder):
    cases=folder/'queries.lines'
    cases.write_text(''.join(' '.join(trial(w))+'\n' for w in ['a6h','a1h','c2v','b2h']))
    hints=folder/'advice'
    hints.write_text('0 0 1 4\n')
    passed=rejected=0
    for stock in (5,10):
        for d,sign in [(25,1),(23,-1),(20,-1),(22,1)]:
            opt=SimpleNamespace(input=cases,engine=engine,verify=verifier,hints=hints,fence=13,bits=15,slots=16,sign=sign,target=d,limit=9000,stock=stock,defer_mib=2 if stock==10 else 0)
            dest=folder/f'{stock}-{d}-{sign}'
            recorded,n=run(opt,dest,save=True)
            repeated,m=run(opt,dest)
            check(n==m and recorded==repeated)
            passed+=1
            check(all((end<=d if sign>0 else end>=d) for k,r,p,i,end in recorded))
            base=json.loads((dest/'recipe.json').read_text())
            for field,val in [('records',n+1),('sha256','Z'),('answers',len(recorded)+1),('used_bytes',-1),
                              ('stock',15-stock),('stock',11),('defer_mib',-1),('defer_mib',1025)]:
                (dest/'recipe.json').write_text(json.dumps({**base,field:val}))
                try:
                    with contextlib.redirect_stdout(io.StringIO()):run(opt,dest)
                except ValueError:rejected+=1
                else:raise ValueError(field)
            (dest/'recipe.json').write_text(json.dumps(base))
            (dest/'matches.log').write_text('not a transcript\n')
            try:
                with contextlib.redirect_stdout(io.StringIO()):run(opt,dest)
            except ValueError:rejected+=1
            else:raise ValueError('forged answers')
    check((passed,rejected)==(8,72))
    print('Replayed eight matching searches at five and ten walls. Rejected 72 altered result sets.')

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    opt=arg.parse_args()
    with tempfile.TemporaryDirectory() as work:test(opt.engine,opt.verify,Path(work))
