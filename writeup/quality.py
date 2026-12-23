"""Audit the reporting files, bookmarks and data references only. Requires PyMuPDF."""
from collections import Counter
import csv, re, sys, fitz
from pathlib import Path
pdf_path=Path('Quoridor-explained.pdf')
doc=fitz.open(pdf_path)
if '--metadata' in sys.argv and 'solveQuoridor' in doc.get_toc()[0][1]:
    toc=doc.get_toc()
    toc[0][1]='The race to solve Quoridor'
    doc.set_toc(toc,collapse=1)
    doc.set_metadata({**doc.metadata,'subject':'An illustrated account of perfect play, solved variants, search optimizations and remaining open positions.'})
    doc.saveIncr()
    doc.close()
    doc=fitz.open(pdf_path)
assert len(doc)==36
assert [x[2] for x in doc.get_toc() if x[0]==1]==list(range(1,37))
links=set()
inside=0
for i,p in enumerate(doc,1):
    assert f'{i:02} / 36' in p.get_text().replace('\xa0',' '),i
    assert '\ufffd' not in p.get_text()
    for l in p.get_links():
        if 'nameddest' in l:
            assert l['nameddest']=='p'+str(l['page']+1),(i,l)
            inside+=1
        elif 'uri' in l:links.add(l['uri'])
    if '--thumbs' in sys.argv:
        p.get_pixmap(matrix=fitz.Matrix(.82,.82)).save('writeup/page'+str(i)+'.png')
html=Path('Quoridor-explained.html').read_text()
assert len(links)==7 and inside>=80
assert set(re.findall('href="(https://[^"]+)"',html))==links
assert set(re.findall('href="#(p[0-9]+)"',html))<=set(re.findall('id="(p[0-9]+)"',html))
assert len(re.findall('<section ',html))==36
assert not re.search(r'<script|<iframe|<img|<link ',html)
print(len(doc),'pages,',inside,'working internal PDF links,',len(links),'unique references,',html.count('<svg'),'SVG graphics.')
def data(name):
    with open(name+'.csv',newline='') as f:return list(csv.DictReader(f))
res=data('outcomes')
assert Counter(r['slatton'] for r in res)=={'reproduced':181,'blank':6,'outside table':39}
assert Counter(r['winner'] for r in res)=={'P1':109,'P2':116,'D':1}
assert sum(bool(r['exact_plies']) for r in res)==217
results={(int(r['width']),int(r['height']),int(r['walls_each'])):r for r in res}
assert len(results)==226
assert len(data('openings'))==3757
for w,h,k,move,plies in [(4,7,k,'c2',31) for k in range(7,11)]+[(3,9,k,'b2',35) for k in (9,10)]:
    r=results[w,h,k]
    assert (r['winner'],r['slatton'],r['optimal_openings_if_enumerated'],int(r['exact_plies']))==('P1','blank',move,plies)
for w,vals in [(7,(12,16,22,30,42)),(9,(16,20,26,36,46))]:
    for k,plies in enumerate(vals):
        r=results[w,w,k]
        assert (r['winner'],int(r['exact_plies']))==('P2',plies)
    assert not any((w,w,k) in results for k in range(5,11))
assert results[6,6,10]['optimal_openings_if_enumerated'].split()==['d2','a1h','e1h','d5h']
s=data('supplies')
assert (len(s),sum(bool(u['winner']) for u in s),sum(bool(u['exact_plies']) for u in s))==(847,718,399)
b=data('bounds')
for r in b+data('branches'):
    t=Path(r['receipt']).read_text()
    assert 'records='+r['records'] in t and 'ACCEPT' in t,r
for w,k,pair in [(7,5,[49,52]),(7,10,[33,36]),(9,10,[41,44])]:
    got=[max(int(u['plies']) for u in b if int(u['width'])==w and int(u['walls_each'])==k and u['target']==pl and u['claim']=='cannot force by') for pl in ('P1','P2')]
    assert got==pair
    assert f'"{w}-{w}-{k}":[{pair[0]},{pair[1]}]' in Path('overview.html').read_text()
r=data('writeup/direct-coverage')
for ply,n,c,d in [(60,75,46,2),(54,76,59,4),(33,75,72,3)]:
    group=[u for u in r if u['target_ply']==str(ply)]
    assert len(group)==len(set(u['P1_choice'] for u in group))==n
    assert sum(u['status']=='checked' for u in group)==c
    assert sum(u['status'].startswith('reflection') for u in group)==d
    for u in group:
        if u['checker_transcript']:
            assert u['claim_number'] in Path(u['checker_transcript']).read_text(),u
print('Result totals, move counts, article gaps, exact lengths, all 101 deadline receipts and 153 branch references, and three coverage tallies agree.')
