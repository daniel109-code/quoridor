#!/usr/bin/env python3
"""Replay the three ten-wall certificates for the unique turn-38 move e7."""
from pathlib import Path
import argparse, csv, hashlib, re, subprocess as sp
from branches import inventory, Branch
from strategy_hints import encode
from seven_order import Position, CELLS, WALLS, check
from order_gate import finish_now
from replay import replay

BASE='d6h d3h c6v c4v f1h d2v f4h f5h e2h'
DENY='7-7-10-36.d3h-d2v-f4h-f5h-e2h'
PART=DENY.replace('10-36','10-38')
WIN='7-7-10-38.e7-break'
decode={encode(m,2):m for m in [*CELLS,*WALLS]}

def actions(prefix):
    s=Position(stock=(10,10))
    for move in prefix:
        s=s.apply(move)
        check(s,prefix)
    legal=dict(s.legal())
    check(not finish_now(s))
    for m in decode.values():
        try:replay(7,7,10,2,[*prefix,m],complete=False)
        except ValueError:check(m not in legal,prefix,m)
        else:check(m in legal,prefix,m)
    return legal

def run(case,folder,partial=False,*,expected_missing=None):
    key=case.key
    prefix=case.line.split()
    legal=actions(prefix)
    _,_,p,t,left=case.request()
    with case.solver(folder) as engine:
        with sp.Popen([folder/'verify','--watch-win' if case.win else '--watch-deny'],
                      stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE) as verifier:
            checksum=hashlib.sha256()
            for chunk in iter(lambda:engine.stdout.read(1<<18),b''):
                checksum.update(chunk)
                verifier.stdin.write(chunk)
            verifier.stdin.close()
            receipt=verifier.stdout.read().decode().strip()
            log=verifier.stderr.read().decode()
            status=3 if partial else 0
            check(engine.wait()==status and verifier.wait()==status)
    check(receipt==Path('results',f'verify-{key}.log').read_text().strip())
    check(log==Path('results',f'coverage-{key}.log').read_text())
    check(checksum.hexdigest()==case.digest(),key,checksum.hexdigest(),case.digest())
    match=re.fullmatch(r'INCOMPLETE records=(\d+)' if partial else case.expected(),receipt)
    check(match,receipt)
    n=int(match[1])
    lines=log.splitlines()
    check(lines[0]==f'AUDIT 7x7 stock=10 target=P2 turns={left} sign={1 if case.win else -1} total={len(legal)} prefix={case.encoded()},')
    covered={}
    for i,record in enumerate(lines[1:-1],1):
        m=re.fullmatch(r'COVER (\d+) records=(\d+) remaining=(\d+) reply=(-?\d+)',record)
        action,num,left,reply=map(int,m.groups())
        a=decode[action]
        check(a in legal and a not in covered and left==len(legal)-i and 0<num<=n,record)
        r=decode[reply]
        replay(7,7,10,2,[*prefix,a,r],complete=r in finish_now(legal[a]))
        covered[a]=r,num
    missing=set(legal)-set(covered)
    if expected_missing is None:expected_missing={'e7'} if partial else set()
    check(missing==expected_missing,missing)
    trailer=f'COVERED {len(covered)}/{len(legal)} missing='
    check(lines[-1].startswith(trailer))
    rest=lines[-1][len(trailer):]
    check(not rest or re.fullmatch(r'(?:[0-9]+,)+',rest))
    check(sorted(decode[int(j)] for j in rest.split(',') if j)==sorted(missing))
    print(key,len(covered),'of',len(legal),'moves,',n,'records checked')
    return covered,n

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=Path('build'))
    parser.add_argument('--csv',type=Path)
    opt=parser.parse_args()
    cases={b.key:b for b in inventory}
    lower=cases[DENY]
    upper=cases[WIN]
    check(lower.line==BASE and not lower.win and upper.line==BASE+' e7' and upper.win)
    partial=Branch(PART,BASE,'',False,lower.options)
    slow,n1=run(lower,opt.folder)
    alternatives,n2=run(partial,opt.folder,True)
    fast,n3=run(upper,opt.folder)
    check(len(slow)==33 and set(slow)-set(alternatives)=={'e7'} and len(fast)==35)
    check(sum(v[0]=='f7' for v in fast.values())==32)
    print('7x7 with ten walls each after',BASE)
    print('P2 wins in exactly 29 more plies, on turn 38. Only e7 preserves this time.')
    print('P2 can answer 32 of 35 replies with f7.',n1+n2+n3,'records checked in all.')
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['opening','turn','move','P2 wins by 38','answer','claim','file'])
            for m,(r,num) in sorted(slow.items()):
                w.writerow([BASE,10,m,'yes' if m=='e7' else 'no',*alternatives.get(m,('',n3)),WIN if m=='e7' else PART])
            for m,(r,num) in sorted(fast.items()):w.writerow([upper.line,11,m,'yes',r,num,WIN])
if __name__=='__main__':main()
