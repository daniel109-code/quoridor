#!/usr/bin/env python3
"""Check all allocations of the initial stocks together and propagate monotone implications."""
import csv
from pathlib import Path
import argparse
import subprocess as sp
from article import read, values

folder=Path('results/supplies')


def parse(path,n,total):
    from stockboundary import read_totals
    return {(n,u,v):rows for (u,v),rows in read_totals(path,n,n,10,total).items()}


def disk_totals():
    """Larger fixed-total games include one-wall thresholds on disk."""
    games={}
    for path in sorted(folder.glob('*.op2')):
        n,total=map(int,path.stem.split('-'))
        head=path.read_bytes().split(b'\n',1)[0].decode()
        if head!=f'OP2 {n} {n} 10 {total}' or n<6 or n>9:
            raise ValueError(f'Bad disk stock header in {path}')
        data=parse(path.with_suffix('.wdl'),n,total)
        if total%2==0:
            k=total//2
            f=Path(f'results/{n}-{n}-{k}.wdl')
            if values(data[n,k,k])!=values(read(f,(n,n,k))):
                raise ValueError(f'Inconsistent projection in {path}')
        print(f'{n}×{n} total {total} adds {len(data)} allocations with '
              f'{sum(len(v)-1 for v in data.values())} first moves.')
        games.update(data)
    return games


def totals(maxn=5,partial=False):
    games={}
    openings=matched=direct=common=0
    for n in range(3,maxn+1):
        for total in range(21):
            file=folder/f'{n}-{total}.wdl'
            if partial and (not file.exists() or not file.with_suffix('.wlog').is_file()
                            or 'layer  0 ' not in file.with_suffix('.wlog').read_text()):
                continue
            base=parse(file,n,total)
            second=file.with_suffix('.txt')
            exact=parse(second,n,total) if second.is_file() else {}
            for key,rows in base.items():
                side,a,b=key
                openings+=len(rows)-1
                if key in exact:
                    if values(rows)!=values(exact[key]):
                        raise ValueError(f'Outcome mismatch {key}')
                    rows=exact[key]
                    matched+=len(rows)-1
                    direct+=1
                if a==b:
                    other=read(Path(f'results/{n}-{n}-{a}.txt'),(n,n,a))
                    if (rows if exact else values(rows))!=(other if exact else values(other)):
                        raise ValueError(f'Equal-stock conflict {key}')
                    common+=len(rows)-1
                    rows=other
                games[key]=rows
    print(f'Checked {len(games)} total allocations including {direct} with exact distances. '
          f'{openings} first moves, {matched} cross-checked in both engines, '
          f'{common} compared with previous equal-stock results.')
    return games


def collect(games):
    # The outer index orders the stocks by P1 and P2, independently of
    # who has a winning strategy. A source covers a rectangle in this grid.
    positive=[]
    negative=[]
    outcomes=[]
    info={}
    def solved(n,a,b,player,t):
        key=n,a,b
        outcomes.append((key,player))
        if player=='D' or not t or int(t)<1:return
        t=int(t)
        if t%2!=(player=='P1'):raise ValueError(f'bad distance at {key}')
        positive.append((key,player,t))
        negative.append((key,player,t-2))
    for (n,a,b),rows in games.items():
        solved(n,a,b,*rows['root'])
        info[n,a,b]=(
            'optimal' if rows['root'][1] is not None else 'outcome',
            ' '.join(k for k,v in rows.items() if k!='root' and v==rows['root']))
    with open('outcomes.csv') as t:
        for r in csv.DictReader(t):
            n=int(r['width']);a=int(r['walls_each'])
            if int(r['height'])==n and 3<=n<=9:
                solved(n,a,a,r['winner'],r['exact_plies'])
    with open('bounds.csv') as t:
        for r in csv.DictReader(t):
            n=int(r['width']);a=int(r['walls_each'])
            if int(r['height'])!=n or n<3 or n>9:continue
            val=(n,a,a),r['target'],int(r['plies'])
            if r['claim']=='win by':
                positive.append(val);outcomes.append(val[:2])
            else:negative.append(val)
    with open('odds.csv') as t:
        for r in csv.DictReader(t):
            key=tuple(int(r[c]) for c in ('side','p1_stock','p2_stock'))
            val=key,r['winner'],int(r['plies'])
            if r['claim']=='win by':
                positive.append(val);outcomes.append(val[:2])
            else:negative.append(val)
    def improved(src,k,p):
        n,a,b=src
        m,x,y=k
        return n==m and ((x>=a and y<=b) if p=='P1' else (x<=a and y>=b))
    def text(key):
        return '-'.join(map(str,key))
    def evidence(k,p,win):
        choices=(positive if win else negative)
        # When equally strong, prefer direct results and then nearer points.
        data=[(t if win else -t,abs(k[1]-s[1])+abs(k[2]-s[2]),s)
              for s,q,t in choices if q==p and (improved(s,k,p) if win else improved(k,s,p))]
        if not data:return ('','')
        t,_,s=min(data)
        return abs(t),text(s)
    full={}
    for n in range(3,10):
        for a in range(11):
            for b in range(11):
                k=n,a,b
                found={}
                for p in ['P1','P2']:
                    opts=[(abs(s[1]-a)+abs(s[2]-b),s) for s,q in outcomes if q==p and improved(s,k,p)]
                    if opts:found[p]=min(opts)[1]
                draws=[s for s,q in outcomes if q=='D' and s==k]
                if len(found)>1 or (found and draws):raise ValueError(f'Inconsistent outcomes for {k}')
                winner=next(iter(found),'D' if draws else '')
                source=text(found[winner]) if found else text(k) if draws else ''
                limits={p:evidence(k,p,False) for p in ('P1','P2')}
                exact=upper=via=''
                if found:
                    upper,via=evidence(k,winner,True)
                    lower=limits[winner][0]
                    if upper and lower!='':
                        if upper<=lower:raise ValueError(f'Incorrect bounds for {k}')
                        if upper==lower+2:exact=upper
                full[k]=[n,a,b,winner,exact,source,upper,via,*limits['P1'],*limits['P2'],
                         *info.get(k,('',''))]
        group=[r for k,r in full.items() if k[0]==n]
        print(f'{n}×{n}  {sum(bool(r[3]) for r in group)} determined, '
              f'{sum(bool(r[4]) for r in group)} exact lengths, '
              f'{sum(r[3]=="D" for r in group)} draws')
    return full


def generate(folder_out,bin_path,n,total,threads,engine):
    suffix='txt' if engine=='exact' else 'wdl'
    path=folder_out/f'{n}-{total}.{suffix}'
    tmp=folder_out/f'.{n}-{total}.{suffix}'
    with tmp.open('w') as stream,path.with_suffix('.log' if engine=='exact' else '.wlog').open('w') as log:
        sp.run([bin_path/engine,str(n),str(n),'10',str(threads),'--total',str(total)],
               check=True,stdout=stream,stderr=log)
    parse(tmp,n,total)
    tmp.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--partial',action='store_true')
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--run',choices=['threshold','exact','both'])
    parser.add_argument('--folder',type=Path,default=Path('build'))
    parser.add_argument('--destination',type=Path)
    parser.add_argument('--size',type=int,choices=[3,4,5])
    parser.add_argument('--total',type=int,choices=range(21))
    parser.add_argument('--threads',type=int,default=1)
    args=parser.parse_args()
    if args.run:
        if not args.destination:parser.error('Specify --destination for the regenerated tables')
        args.destination.mkdir(parents=True,exist_ok=True)
        for n in [args.size] if args.size else (3,4,5):
            for total in [args.total] if args.total is not None else range(21):
                for engine in ['threshold','exact'] if args.run=='both' else [args.run]:
                    generate(args.destination,args.folder,n,total,args.threads,engine)
        return
    games=totals(partial=args.partial)
    if args.csv:
        if len(games)!=363:raise ValueError('Missing total-score files')
        games.update(disk_totals())
        data=collect(games)
        with args.csv.open('w') as f:
            writer=csv.writer(f,lineterminator='\n')
            writer.writerow(('side p1_stock p2_stock winner exact_plies outcome_source win_by upper_source '
                             'p1_cannot_force_by p1_lower_source p2_cannot_force_by p2_lower_source '
                             'opening_kind small_board_best_openings').split())
            writer.writerows(data.values())


if __name__=='__main__':main()
