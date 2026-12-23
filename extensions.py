#!/usr/bin/env python3
"""Find legal P2 replies that have a checked answer to every P1 continuation.

Only join already checked results. Verify the immediate moves independently
with --audit. These are scheduling records for the contributing proof runs.
"""
from pathlib import Path
from first_reuse import read_transcript
from seven_order import check,play,CELLS,WALLS,audit,reflected
from pawnlift import watch
from order_gate import finish_now
from replay import replay
from collections import Counter,defaultdict
import argparse,csv

def request_lines(path):
    for line in path.read_text().splitlines():
        if line.strip() and not line.startswith('#'):yield tuple(line.split())

def parents(lines,crosscheck=False):
    for line in lines:
        s=play(line[:-1])
        check(s.who and not finish_now(s),line)
        t=s.apply(line[-1])
        check(t and not finish_now(t),line)
        kids=dict(t.legal())
        if crosscheck:
            replay(7,7,5,2,line,complete=False)
            check(audit(t,line)==len(kids))
        yield line,t,kids

def restricted_book(tags,coverage):
    from opening_book import Book
    b=Book()
    for tag in tags:
        base='7-7-5-60.list-'+tag
        file=Path('scratch',base+'.lines')
        keys=list(request_lines(file))
        path=Path('results','map-'+base+'.log')
        for entry in read_transcript(path,keys):b.add(*entry)
    for tag in coverage:
        for entry in watch(Path('results','coverage-7-7-5-60.'+tag+'.log'),60):b.add(*entry)
    return b

def add_parents(book,lines,crosscheck=False):
    for line,t,kids in parents(sorted(lines,key=lambda s:-len(s)),crosscheck):
        if book.at(t,len(line)):
            # An independently proven P1 turn already accounts for all
            # its children. The parent is obtained by the indicated move.
            ref=book.table[t.normal()]
            book.put(play(line[:-1]),ref[0]+1,'same continuation',line[:-1],line[-1],ref[4])
            yield line,len(kids),[],1
            continue
        d=1
        missing=[]
        for m,q in kids.items():
            won=finish_now(q)
            if won:
                if crosscheck:replay(7,7,5,2,[*line,m,won[0]])
                continue
            info=book.table.get(q.normal())
            if not info or info[0]+len(line)//2>30:
                missing.append((m,q))
                continue
            d=max(d,info[0])
        if not missing:
            # One P2 move and every P1 reply use one P2 turn in total.
            # The maximum of the reply bounds is valid for this P1 node.
            src=('extension '+' '.join(line),len(kids))
            book.put(t,d,'all replies checked',line,'',src)
            book.put(play(line[:-1]),d+1,'forced reply',line[:-1],line[-1],src)
        yield line,len(kids),missing,0

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('lines',type=Path)
    arg.add_argument('--list',nargs='*',default=[])
    arg.add_argument('--watch',nargs='*',default=[])
    arg.add_argument('--full',action='store_true')
    arg.add_argument('--audit',action='store_true')
    arg.add_argument('--out',type=Path)
    arg.add_argument('--csv',type=Path)
    opt=arg.parse_args()
    lines=list(request_lines(opt.lines))
    book=restricted_book(opt.list,opt.watch)
    if opt.full:
        from opening_book import read_book
        alt=read_book(Path('build/verify'),False)
        for k,r in alt.table.items():book.put(k,*r)
    gaps={};rows=[];complete=total=checked=0
    for line,n,unresolved,hit in add_parents(book,lines,opt.audit):
        for m,q in unresolved:gaps.setdefault((len(line)+1,q.normal()),(*line,m))
        rows.append([' '.join(line[:-1]),line[-1],n,n-len(unresolved),hit,' '.join(m for m,q in unresolved)])
        total+=n;checked+=n-len(unresolved);complete+=not unresolved
        print(' '.join(line),n-len(unresolved),'of',n,'remaining',len(unresolved),*(m for m,q in unresolved[:10]))
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('history P2 replies covered direct missing'.split());w.writerows(rows)
    if opt.out:
        with opt.out.open('w') as f:
            for v in gaps.values():print(*v,file=f)
    print(complete,'of',len(lines),'parents.',checked,'of',total,'replies covered. Uncovered positions',len(gaps))
if __name__=='__main__':main()
