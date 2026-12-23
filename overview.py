#!/usr/bin/env python3
"""Build a self-contained, offline table of the completed and open variants."""
import csv
import json
from pathlib import Path
from article import reference


def main():
    with open('outcomes.csv') as t:
        values=list(csv.DictReader(t))
    rows={}
    pairs=set()
    for r in values:
        w,h,k=[int(r[n]) for n in ('width','height','walls_each')]
        pairs.add((w,h))
        key=f'{w}-{h}-{k}'
        example=Path('lines',key+'.moves')
        if not example.is_file():example=Path('policy-lines',key+'.moves')
        f=Path('results',key+'.txt')
        if not f.exists() or '\nroot ' not in f.read_text():f=f.with_suffix('.wdl')
        if example.exists():r['line']=example.read_text()
        if f.is_file() and '\nroot ' in f.read_text():r['openings']=f.read_text().splitlines()[2:]
        rows[key]=r
    limits={}
    with open('bounds.csv') as t:
        for r in csv.DictReader(t):
            key='-'.join(r[k] for k in ('width','height','walls_each'))
            if r['claim']=='cannot force by':
                i=int(r['target'][1])-1
                pair=limits.setdefault(key,[0,0])
                pair[i]=max(pair[i],int(r['plies']))
            elif key in rows and not rows[key]['exact_plies']:
                rows[key]['upper']=min(rows[key].get('upper',10000),int(r['plies']))
    branches={}
    with open('branches.csv') as t:
        for r in csv.DictReader(t):
            key='-'.join(r[k] for k in ('size','size','walls_each'))
            branches.setdefault(key,[]).append([r[k] for k in
                  ('prefix','first_reply','target','total_plies','claim')])
    by_stock={}
    with open('supplies.csv') as t:
        for r in csv.DictReader(t):
            n,u,v=(r[k] for k in ('side','p1_stock','p2_stock'))
            key='-'.join((n,u,v))
            entry={k:v for k,v in r.items() if v and k not in ('side','p1_stock','p2_stock')}
            if u==v and 'line' in rows.get(f'{n}-{n}-{u}',{}):
                entry['line']=rows[f'{n}-{n}-{u}']['line']
            example=Path('odds-lines',key+'.moves')
            if example.is_file():entry['line']=example.read_text()
            by_stock[key]=entry
    if len(by_stock)!=847:raise ValueError('incomplete stock table')
    floors=limits['9-9-10']
    article={(w,h) for (w,h,k),_ in reference()}
    inputs={'data':rows,'limits':limits,'squares':[(n,n) for n in range(3,10)],
            'branches':branches,'stocks':by_stock,
            'article':sorted(article,key=lambda x:(x[1],x[0])),
            'all':sorted(pairs,key=lambda x:(x[1],x[0]))}
    template=Path('overview_template.html').read_text()
    out=(template.replace('%%DATA%%',json.dumps(inputs,separators=(',',':'),ensure_ascii=False).replace('</','<\\/'))
         .replace('%%P1%%',str(floors[0])).replace('%%P2%%',str(floors[1]))
         .replace('%%TOTAL%%',str(len(rows))))
    Path('overview.html').write_text(out)


if __name__=='__main__':
    main()
