#!/usr/bin/env python3
"""Measure first-wall coverage, including positions reached by changing the move order.

This is a work list assembled from earlier checker transcripts. It does not
replace a fresh end-to-end verification or assert a win at the initial board.
"""
from collections import Counter, defaultdict
from argparse import ArgumentParser
import csv, hashlib, subprocess, re
from pathlib import Path
from seven import decode, check
from seven_progress import cases,reflected
from seven_order import play, WALLS, CELLS, source_claims, audit
from pawnfront import tree, obligations,finish
from replay import replay
from doublewalls import validate

def watch(path,deadline):
    lines=path.read_text().split('\n')[:-1]
    if not lines:return
    q=re.fullmatch(r'AUDIT 7x7 stock=5 target=P2 turns=(\d+) sign=1 total=(\d+) prefix=([\d,]*)',lines[0])
    check(q,lines[0])
    line=tuple(decode(int(t),2) for t in q[3].rstrip(',').split(',') if t)
    check(int(q[1])*2+len(line)==deadline and not len(line)%2)
    s=play(line)
    actions=dict(s.legal())
    check(len(actions)==int(q[2]))
    previous=0
    for value in lines[1:]:
        if value.startswith('COVERED '):
            check(value.startswith(f'COVERED {int(q[2])-len(actions)}/{q[2]} missing='))
            continue
        if value.startswith('REJECT claim '):
            check(value==lines[-1]);break
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',value)
        check(m,value)
        j=decode(int(m[1]),2)
        check(j in actions and int(m[2])>=previous and int(m[3])==len(actions)-1)
        previous=int(m[2])
        r=decode(int(m[4]),2) if int(m[4])>=0 else ''
        actions.pop(j)
        yield (*line,j),r,path,previous,deadline

def packages(verifier,refresh):
    # Recheck newly added files. Cache receipts only to help schedule later work.
    folders=[Path('certificates/first-60')]
    for folder in folders:
        cache=Path('scratch/lift')
        cache.mkdir(exist_ok=True,parents=True)
        for src in sorted(folder.glob('*.qb.zst')):
            note=cache/(src.name+'.txt')
            ident=f'{src.stat().st_size} {src.stat().st_mtime_ns}'
            if refresh or not note.exists() or note.read_text().splitlines()[0]!=ident:
                print('Checking',src.name,flush=True)
                result,n=validate(src,verifier,60,free_path=True)
                items=[ident]+[f'{idx} {reply or "-"} {" ".join(line)}' for state,line,reply,idx in result.values()]
                note.write_text('\n'.join(items)+'\n')
            for row in note.read_text().splitlines()[1:]:
                idx,r,*line=row.split()
                yield tuple(line),r if r!='-' else '',src,int(idx),60

def receipts():
    for case in cases[:2]:
        for m,(r,f,k) in source_claims(case).items():
            yield (*case.prefix.split(),m),r,Path(f),k,case.deadline
    for target in [54,60]:
        for f in sorted(Path('results').glob(f'coverage-7-7-5-{target}.order-*.log')):
            yield from watch(f,target)
    for f in ('b2h-right','c4h-d2','c3-c4-d3','e5','c3v-left','c3v-right'):
        path=Path(f'results/coverage-7-7-5-54.{f}.log')
        if path.exists():yield from watch(path,54)
    for f in ('b3-final','c4-final','c2-final'):
        path=Path(f'results/coverage-7-7-5-60.{f}.log')
        if path.exists():yield from watch(path,60)

def register(book,line,answer,source,index,target,verify):
    root=play(line)
    check(root.who==1)
    if len(root.walls)>1:return
    left=target//2-len(line)//2
    trace=(str(source),index,' '.join(line),answer)
    def put(s,d,kind):
        k=s.normal()
        if k not in book or d<book[k][0]:book[k]=(d,kind,*trace)
    put(root,left,'checked')
    if not answer:return
    pos=root.apply(answer)
    if pos is None:
        check(answer in finish(line,2));return
    prefix=(*line,answer)
    replay(7,7,5,2,prefix,complete=False)
    if len(pos.walls)>1:return
    if verify:audit(pos,prefix)
    check(not finish(prefix,1))
    # A verified choice certifies every legal opponent continuation.
    put(pos,left-1,'after P2')
    for j in (CELLS if pos.walls else [*CELLS,*WALLS]):
        state=pos.apply(j)
        if state:put(state,left-1,'different order')

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--verify',type=Path,default=Path('build/verify'))
    parser.add_argument('--refresh',action='store_true')
    parser.add_argument('--audit',action='store_true')
    parser.add_argument('--no-files',action='store_true')
    parser.add_argument('--queue',type=Path)
    parser.add_argument('--table',type=Path)
    opt=parser.parse_args()
    table,edges,todo,terminal=tree(opt.audit)
    pending,instant=obligations(table)
    book={}
    for item in receipts():register(book,*item,opt.audit)
    if not opt.no_files:
        for item in packages(opt.verify,opt.refresh):register(book,*item,opt.audit)
    from first_reuse import targets, read_transcript
    keys=targets()
    for path in sorted(Path('results').glob('map-7-7-5-60.map-*.log')):
        for item in read_transcript(path,keys):register(book,*item,opt.audit)
    rows=[];missing=defaultdict(list)
    tally=defaultdict(Counter)
    for key,paths in sorted(table.items()):
        ply,state=key
        seq=paths[0]
        if key in instant:
            source,idx,basis,r='goal','','',instant[key][1]
            status='finish'
        elif state in book and book[state][0]<=30-ply//2:
            d,status,source,idx,basis,r=book[state]
        else:
            status='open'
            source,idx,basis,r='','','',''
            missing[seq[:-1]].append(seq[-1])
        tally[ply][status]+=1
        rows.append([ply,' '.join(seq),status,source,idx,basis,r])
    for p,v in sorted(tally.items()):print('Ply',p,'distinct',sum(v.values()),'open',v['open'],'methods',dict(v))
    print('Total first wall positions',len(rows),'unresolved',sum(map(len,missing.values())))
    if opt.table:
        with opt.table.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('ply representative status earlier_check record basis earlier_P2_reply'.split())
            w.writerows(rows)
    if opt.queue:
        with opt.queue.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('target_ply P1_walls prefix P1_next count'.split())
            for path in sorted(missing,key=lambda p:(-len(p),p)):
                moves=sorted(missing[path])
                w.writerow([60,1,' '.join(path),' '.join(moves),len(moves)])
if __name__=='__main__':main()
