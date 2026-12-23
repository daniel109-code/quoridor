#!/usr/bin/env python3
"""Check strategy composition, the clock, reflection and both kinds of claim."""
from pathlib import Path
from types import SimpleNamespace
import argparse,contextlib,io,tempfile,json
from reply_tree import Plan,board,legal_audit
from seven_order import check,play
from replay_set import run

def rejected(run):
    try:run()
    except ValueError:return
    raise AssertionError('unexpected acceptance')

def test(path,engine,verify):
    def plan(deadline=12,deny=False,stock=0):
        return Plan(SimpleNamespace(deadline=deadline,stock=stock,deny=deny,
            engine=engine,verify=verify,audit=True,draft=False))
    def make(tag,target,sign,lines):
        src=path/(tag+'.txt');src.write_text(''.join(i+'\n' for i in lines))
        o=SimpleNamespace(input=src,stock=0,engine=engine,verify=verify,hints=None,
            target=target,sign=sign,limit=100000,bits=14,slots=16,fence=0)
        f=path/tag
        found,n=run(o,f,save=True)
        check(n>0 and len(found)==len(lines),found)
        return f
    # Reducing to a pawn-only race gives a small game with known shortest win.
    with contextlib.redirect_stdout(io.StringIO()):
        W=make('win',12,1,['c1','d2'])
        A=make('wing',12,1,['c1'])
        B=make('straight',12,1,['d2'])
        D=make('deny',11,-1,['c1','d2'])
        L=make('limit',10,-1,['d2 c7','d2 d6'])
        p=plan();p.load(W)
        check(p.root(()) and not p.gaps and p.stats=={'all':1,'proof':3})
        check(sum(int(row[-1]) for row in p.output if row[1]=='proof')==1)
        check(p.assess(board(('d2',),0),3)[0]>0)
        check(board(('c1','c7','d1','d7','d2'),0)==board(('d2',),0))
        check(p.assess(board(('d2',),0),5)[0]>0)
        a=plan();a.load(A);check(not a.root(()) and len(a.gaps)==1)
        b=plan();b.load(B);check(not b.root(()) and len(b.gaps)==1)
        u=plan();u.load(A);u.load(B);check(u.root(()) and not u.gaps)
        early=plan(10);early.load(W);check(not early.root(()))
        late=plan(14);late.load(W);check(late.root(()))
        d=plan(11,True);d.load(D);check(d.root(()))
        l=plan(10,True);l.load(L);check(l.root(('d2',)) and l.stats['proof']==3)
        check(l.assess(board(('d2','c7'),0),10)==(0,'limit',''))
        # A supplied move must cover every reply before it is accepted.
        h=plan(12);h.choice(('d2','d6'));check(not h.root(()) and h.gaps)
        # Repeated pawn shuttles leave the board unchanged but use four plies.
        before=('c1','c7','d1','d7')
        check(not p.root(before))
        denied=plan(11,True);denied.load(D);check(denied.root(before))
        # Near the goal a player may have an immediate win.
        r=tuple('c1 d6 c2 d5 c3 d4 c4 d3 c5 d2'.split())
        t=plan(12);check(t.root(r) and t.stats['goal']>0)
        win=tuple('d2 c7 d3 c6 d4 c5 d5 c4 d6 c3'.split())
        bad=plan();check(bad.assess(board(win,0),10)[1]=='lost')
        check(bad.assess(board(r+('c6',),0),11)[1]=='goal')
        legal_audit(play(r,stock=0),r,0)
        rejected(lambda: plan(11,True).load(W))
        rejected(lambda: plan(12,False,1).load(W))
        rejected(lambda: plan(13).load(W))
        rejected(lambda: plan().choice(('d2',)))
        rejected(lambda: plan().choice(('d2','d4')))
        rejected(lambda: plan().choice(('d2','a1h')))
        rejected(lambda: plan().root(('c1',)))
        rejected(lambda: plan().root(('d4','d6')))
        for name,value in [('sha256','0'*64),('records',0),('answers',0)]:
            f=W/'recipe.json';s=f.read_text()
            f.write_text(json.dumps({**json.loads(s),name:value}))
            rejected(lambda: plan().load(W));f.write_text(s)
        f=W/'matches.log';s=f.read_bytes();f.write_bytes(s[:-1])
        rejected(lambda: plan().load(W));f.write_bytes(s)
    print('PASS. Both signs, both players, two component proofs, reflection, clock and goals.')
    print('Rejected 8 mismatches or illegal histories and 4 corrupted replay files.')

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    a.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    args=a.parse_args()
    with tempfile.TemporaryDirectory() as work:test(Path(work),args.engine,args.verify)
