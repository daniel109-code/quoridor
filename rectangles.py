#!/usr/bin/env python3
"""Check total-stock solutions on the rectangles left open in the article."""
from argparse import ArgumentParser
import csv
from pathlib import Path
from article import read, values

folder=Path('results/rectangles')


def parse(path,w,h,total):
    from stockboundary import read_totals
    return read_totals(path,w,h,10,total)


def exists(file):
    log=file.with_suffix('.log' if file.suffix=='.txt' else '.wlog')
    return file.exists() and log.is_file() and 'layer  0 ' in log.read_text()


def verify(w,h,writer):
    games={(k,k):read(Path(f'results/{w}-{h}-{k}.txt'),(w,h,k)) for k in range(11)}
    cross=overlap=trials=0
    for total in range(21):
        start=folder/f'{w}-{h}-{total}.wdl'
        if not exists(start):continue
        one=parse(start,w,h,total)
        two=start.with_suffix('.txt')
        exact=parse(two,w,h,total) if exists(two) else {}
        for (a,b),scores in one.items():
            trials+=len(scores)-1
            if (a,b) in exact:
                if values(scores)!=values(exact[a,b]):raise ValueError(f'{w}x{h} {a},{b} engines disagree')
                scores=exact[a,b]
                cross+=len(scores)-1
            if a==b:
                if not (scores==games[a,b] if exact else values(scores)==values(games[a,b])):
                    raise ValueError(f'{w}x{h} {a},{b} earlier calculation disagrees')
                overlap+=len(scores)-1
            else:
                games[a,b]=scores
    print(f'{w}x{h} total-stock checks on {trials} openings. {cross} checked with both solvers and {overlap} against earlier equal-stock games.')
    score={'P1':1,'D':0,'P2':-1}
    def rate(value):
        p,t=value
        return score[p],-score[p]*(t or 0)
    checks=exact=known=0
    results={}
    def interval(v):
        p,t=v
        if p=='D' or t is not None:return rate(v),rate(v)
        return (score[p],-float('inf')),(score[p],float('inf'))
    for a in range(11):
        for b in range(11):
            direct=games.get((a,b),{})
            low,high,ls,hs={},{},{},{}
            for (u,v),rows in games.items():
                lo=a>=u and b<=v
                hi=a<=u and b>=v
                if not (lo or hi):continue
                for move,source in rows.items():
                    if not a and move[-1] in 'hv':continue
                    floor,ceil=interval(source)
                    if lo and (move not in low or floor>low[move]):
                        low[move]=floor;ls[move]=(u,v)
                    if hi and (move not in high or ceil<high[move]):
                        high[move]=ceil;hs[move]=(u,v)
                    if move in direct:checks+=1
            for move in low.keys() & high.keys():
                if low[move]>high[move]:
                    raise ValueError(f'conflicting guarantees at {w}x{h} {a},{b} {move}')
            floor=low.get('root',(-2,0));ceil=high.get('root',(2,0))
            if floor==ceil:
                player={1:'P1',0:'D',-1:'P2'}[floor[0]]
                t=abs(floor[1]) if player!='D' else -1
                exact+=1
            elif floor[0]==1:
                player='P1';t=abs(floor[1]) if floor[1]!=-float('inf') else None
            elif ceil[0]==-1:
                player='P2';t=abs(ceil[1]) if ceil[1]!=float('inf') else None
            else:continue
            u,v=(ls if player=='P1' else hs)['root']
            label='exact' if floor==ceil else 'upper bound' if t is not None else 'winner'
            known+=1
            results[a,b]=player
            choices=' '.join(k for k,vv in direct.items() if k!='root' and vv==direct['root'])
            # An action is a proven fastest choice when its lower bound
            # equals the exact root value. Every alternative must be
            # strictly worse for the list to be exhaustive.
            best=''
            if floor==ceil:
                n=3+(2*(w-1)*(h-1) if a else 0)
                certified=[m for m,x in low.items() if m!='root' and x==floor]
                worse=[m for m,x in high.items() if m!='root' and x<floor]
                if len(certified)+len(worse)==n:best=' '.join(sorted(certified))
            if writer:writer.writerow((w,h,a,b,player,t,label,f'{u},{v}',choices,best,
                    ','.join(map(str,ls.get('root',()))),','.join(map(str,hs.get('root',())))))
    print(f'{checks} monotonicity checks. Verified {known} starting outcomes, including {exact} exact guarantees.')
    if known==121:
        extra={5} if w==3 else {2,4,5}
        for (a,b),winner in results.items():
            rule=a>b or a>=6 or a==b and a in extra
            assert winner==('P1' if rule else 'P2'),(w,h,a,b,winner)
        assert results[5,10]=='P2' and results[6,10]=='P1'
        best='b2' if w==3 else 'c2'
        if (6,10) in games:
            assert [m for m,x in games[6,10].items() if m!='root' and x[0]=='P1']==[best]
        print('Winner rule matched all 121 allocations. P1 wins',sum(v=='P1' for v in results.values()),
              'with equal-stock wins below six at',sorted(extra))
    for u in range(11):
        if (u,10) in games and games[u,10]['root'][0]=='P1':
            print(f'P1 wins with {u} against 10. This implies wins for all {(11-u)*11} starts giving P1 at least {u}.')
            break
    if w==3 and all((a,b) in games and games[a,b]==games[10,10] for a in (9,10) for b in (9,10)):
        print('All 35 results and exact durations identical for the four combinations of nine and ten walls.')
    if w==3 and (6,10) in games and (10,6) in games and games[6,10]['root'][1]:
        assert games[6,10]['b2']==games[10,6]['root']==('P1',35)
        assert [m for m,v in games[10,6].items() if m!='root' and v==('P1',35)]==['b2']
        print('For all 25 games with six through ten per player, b2 is the only fastest move and wins in 35 plies.')
    return games


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--csv',type=Path)
    opt=parser.parse_args()
    file=opt.csv.open('w',newline='') if opt.csv else None
    try:
        writer=csv.writer(file) if file else None
        if writer:writer.writerow(('width','height','P1_stock','P2_stock','winner','plies','status','from_stocks','direct_best_moves','exact_best_moves_if_established','P1_lower_source','P1_upper_source'))
        for w,h in [(3,9),(4,7)]:verify(w,h,writer)
    finally:
        if file:file.close()


if __name__=='__main__':main()
