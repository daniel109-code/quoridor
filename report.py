#!/usr/bin/env python3
"""Build a CSV of complete outcomes and a separate CSV of checked search bounds."""
import csv
from pathlib import Path
import re
from article import read, values, reference
from queries import inventory

root = Path('results')
table = dict(reference())
def key(case):
    return '-'.join(map(str,case))


def tables():
    cases=set()
    for pat in ('*.txt','*.wdl'):
        for f in root.glob(pat):
            if re.fullmatch(r'\d+-\d+-\d+',f.stem) and '\nroot ' in f.read_text():
                cases.add(tuple(map(int,f.stem.split('-'))))
    out = {}
    for case in sorted(cases):
        w,h,k = case
        files = [root / (key(case)+'.'+ext) for ext in ('wdl','txt')]
        finished = [f.is_file() and '\nroot ' in f.read_text() for f in files]
        records = [read(f,case) for f,done in zip(files,finished) if done]
        if any(values(x)!=values(records[0]) for x in records[1:]):
            raise ValueError(f'outcome mismatch {case}')
        scores = records[-1]
        answer = scores['root']
        winner,t = answer
        where = 'outside table'
        if case in table:
            exp = table[case]
            where = 'blank' if exp is None else 'reproduced'
            if exp is not None and winner != exp:
                raise ValueError(f'reference mismatch {case}')
        options = ' '.join(n for n,score in scores.items() if n!='root' and score==answer)
        how = ' + '.join(x for done,x in zip(finished,['threshold','distance']) if done)
        out[case] = [w,h,k,winner,t if t and t>0 else '',options,how,where]
    return out


def proofs():
    receipts = {}
    for p in (root/'small-certificates.log',*sorted(root.glob('verify-*.log'))):
        if not p.is_file():continue
        for line in p.read_text().splitlines():
            if line.startswith('ACCEPT ') and ' records=' in line:
                query,num = line.rsplit(' records=',1)
                if num.isdigit():
                    receipts.setdefault(query,[]).append((int(num),p))
    for q in inventory():
        items=receipts.get(q.expected().rsplit(' records=',1)[0],[])
        if items:
            records,p = min(items)
            yield q,records,p


def save(name,headers,rows):
    with open(name,'w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(headers)
        writer.writerows(rows)


def main():
    outcomes = tables()
    checked = {}
    limits = []
    for q,records,proof in proofs():
        kind = 'win by' if q.win else 'cannot force by'
        limits.append((q.size,q.size,q.stock,'P'+str(q.player),q.plies,kind,records,str(proof)))
        case = (q.size,q.size,q.stock)
        checked[case,q.player,q.plies]=q.win
    for (case,player,t),positive in list(checked.items()):
        if not positive:continue
        exact = checked.get((case,player,t-2)) is False
        w,h,k=case
        row = [w,h,k,'P'+str(player),t if exact else '','',
               'paired certificates' if exact else 'win certificate','outside table']
        prior=outcomes.get(case)
        if prior:
            if prior[3]!=row[3] or (prior[4] and (prior[4]>t or (exact and prior[4]!=t))):
                raise ValueError(f'conflicting outcomes {case}')
            if prior[4] or not exact:
                if not exact and not prior[4] and 'win certificate' not in prior[6]:
                    prior[6]+=' + win certificate'
                if exact and prior[4] and 'paired certificates' not in prior[6]:
                    prior[6]+=' + paired certificates'
                continue
            # A win-only wall sweep lists every winning move. It does not
            # identify the subset that also wins in minimum time.
            if prior[5]:row[6]='threshold + paired certificates'
        outcomes[case]=row
    for (case,player,t),positive in checked.items():
        prior=outcomes.get(case)
        if not positive and prior and prior[3]==f'P{player}' and prior[4] and prior[4]<=t:
            raise ValueError(f'win and defense disagree {case} at {t}')
    save('outcomes.csv',['width','height','walls_each','winner','exact_plies','optimal_openings_if_enumerated','evidence','slatton'],[outcomes[c] for c in sorted(outcomes,key=lambda c:(c[1],c[0],c[2]))])
    save('bounds.csv',['width','height','walls_each','target','plies','claim','records','receipt'],limits)
    print(f'{len(outcomes)} complete outcomes, {len(limits)} verified bounds.')
    print('Square boards, winner followed by plies when known')
    for n in range(3,10):
        row=[]
        for k in range(11):
            a=outcomes.get((n,n,k))
            row.append((a[3]+' '+str(a[4])).strip() if a else '—')
        print(str(n)+'  '+'  '.join(f'{x:>5}' for x in row))
    for i in [1,2]:
        denied = [t for (c,p,t),v in checked.items() if c==(9,9,10) and p==i and not v]
        if denied:print(f'9x9 10 walls each, P{i} cannot force a win by ply {max(denied)}.')


if __name__=='__main__':
    main()
