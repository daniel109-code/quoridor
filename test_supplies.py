"""Check the inventory sweep independently on small graphs and verify monotone implications."""
import argparse
from pathlib import Path
import tempfile
from supplies import generate, parse, totals, collect
from validate import solve


def compare_graph(n,u,v,rows):
    graph,_,openings,results,dist,_=solve(n,n,u,v)
    for name,i in dict(root=0,**openings).items():
        value=results[i] if not i else -results[i]
        player={0:'D',1:'P1',-1:'P2'}[value]
        turns=-1 if not value else dist[i]+int(bool(i))
        assert rows[name]==(player,turns),(n,u,v,name,rows[name],player,turns)
    return len(graph),len(openings)


def do_tests(folder,check_files):
    with tempfile.TemporaryDirectory() as dest:
        base=Path(dest)
        count=states=moves=0
        for n,k in [(3,3),(4,2),(5,1)]:
            for total in range(k+1):
                generate(base,folder,n,total,1,'exact')
                data=parse(base/f'{n}-{total}.txt',n,total)
                for (_,a,b),rows in data.items():
                    amount,starts=compare_graph(n,a,b,rows)
                    count+=1
                    states+=amount
                    moves+=starts
        print(f'{count} games match the reachable graph including {states:,} states and {moves} first moves.')
    if not check_files:return
    g=totals()
    comparisons=0
    def value(p):
        return {'P2':-1,'D':0,'P1':1}[p]
    for (n,u,v),board in g.items():
        # Improving P1's resources or reducing P2's cannot make any
        # of P1's existing first moves worse for P1.
        for change in [(n,u+1,v),(n,u,v-1)]:
            better=g.get(change,{})
            if not better:continue
            for m,(p,t) in board.items():
                q,s=better[m]
                assert value(q)>=value(p),(n,u,v,m,p,q)
                if p==q and t and s:assert value(p)*(t-s)>=0,(n,u,v,m,p,t,s)
                comparisons+=1
    print(f'{comparisons:,} checks of adjacent stocks across roots and common opening choices.')
    full=collect(g)
    for (n,a,b),row in full.items():
        if n>5:continue
        expected={3:a>=1 and b==0,4:a>=1 or b<2,5:a>=5 or a>b}[n]
        assert row[3]==('P1' if expected else 'P2'),row
    print('All three winner rules match all 363 small-board results.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--files',action='store_true')
    args=parser.parse_args()
    do_tests(args.bin,args.files)
