#!/usr/bin/env python3
"""Check that the immutable empty board survives interleaved good and bad replays."""
import csv,random
from pathlib import Path
from replay import replay,blank,parse
from seven_order import Position,audit,check,play

def fails(k,s,complete=False):
    try:replay(7,7,k,2,s,complete=complete)
    except ValueError:return
    raise AssertionError(('accepted invalid prefix',s))

def main():
    empty=blank(7,7)
    n=0
    for folder in ('lines','lead-lines'):
        for p in sorted(Path(folder).glob('*.moves')):
            w,h,k,win,v=parse(p.read_text())
            got=replay(w,h,k,win,v)
            try:replay(w,h,k,win,v,complete=False)
            except ValueError:pass
            else:raise AssertionError(('accepted early goal',p))
            check(got==replay(w,h,k,win,v));n+=1
    print('Saved lines',n,flush=True)
    records=[]
    rng=random.Random(173)
    for game in range(90):
        g=Position()
        line=()
        for step in range(18):
            items=list(g.legal())
            if not items: break
            if (game+step)%5==0:records.append((line,len(items)))
            pawn=[e for e in items if len(e[0])==2]
            m,g=rng.choice(pawn if pawn and rng.random()<0.45 else items)
            line=(*line,m)
    total=0
    for line,n in records:
        check(audit(play(line),line)==n)
        total+=n
        if line:fails(5,(*line,line[-1],line[-1]))
        fails(5,(*line,'a2v','a2h'))
        fails(5,(*line,'c5h','d5h'))
        fails(5,(*line,'f6v','f5v'))
    check(empty==blank(7,7))
    check(audit(Position(),())==75)
    print('Positions',len(records),'legal nonterminal edges',total,'moves checked',121*len(records))
if __name__=='__main__':main()
