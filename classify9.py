#!/usr/bin/env python3
"""Classify every P1 ninth ply in the specified 7x7 five-wall opening."""
from argparse import ArgumentParser
import csv,hashlib,re,subprocess as sp
from pathlib import Path
from branches import inventory,tiny
from seven_order import play,check,audit
from pawnlift import watch
from replay import replay
from order_gate import finish_now

BASE='7-7-5-60.c3v-pair-e3'
PREFIX='d2 d6 d3 d5 c3v d4 d2h e3'
FILES=Path('results')
def regenerate(folder):
    flags=tiny.replace('slots 40','slots 48')+' --similar 3 --batch --prefer d4 --warm 12 --limit 125000000'
    cmd=[folder/'streamwide','7','7','5','2','26','26',*flags.split(),'--hints',f'hints/{BASE}.hints','--proof','-','--line',*PREFIX.split()]
    checksum=hashlib.sha256()
    with sp.Popen(cmd,stdout=sp.PIPE) as solver:
        with sp.Popen([folder/'verify','--watch-win'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE) as verifier:
            for chunk in iter(lambda:solver.stdout.read(1<<18),b''):
                checksum.update(chunk)
                verifier.stdin.write(chunk)
            verifier.stdin.close()
            check(solver.wait()==3 and verifier.wait()==3)
            check(verifier.stdout.read()==(FILES/f'verify-{BASE}.log').read_bytes())
            check(verifier.stderr.read()==(FILES/f'coverage-{BASE}.log').read_bytes())
    check(checksum.hexdigest()==(FILES/f'proof-{BASE}.raw.sha256').read_text().split()[0])

def classification(rebuild=False,folder=Path('build')):
    if rebuild:regenerate(folder)
    seq=tuple(PREFIX.split())
    state=play(seq)
    check(state.who==0 and not finish_now(state))
    options=dict(state.legal())
    check(audit(state,seq)==len(options)==66)
    auditlog=FILES/f'coverage-{BASE}.log'
    count=int(re.fullmatch(r'INCOMPLETE records=(\d+)\n',(FILES/f'verify-{BASE}.log').read_text())[1])
    check(auditlog.read_text().splitlines()[-1].startswith('COVERED 63/66 missing='))
    answers={}
    for line,reply,path,record,ply in watch(auditlog,60):
        name=line[-1]
        check(line[:-1]==seq and name in options and name not in answers and record<=count and ply==60)
        if reply:replay(7,7,5,2,[*line,reply],complete=reply in finish_now(options[name]))
        answers[name]=['yes',reply,path,record]
    check(len(answers)==63)
    escapes=sorted(options.keys()-answers.keys())
    for name in escapes:
        case=next(b for b in inventory if b.key==f'7-7-5-60.c3v-reply-{name}')
        check(not case.win and case.line==PREFIX+' '+name and case.request()==(7,5,2,60,26))
        if rebuild:case.run(folder)
        row=case.row()
        n=int(row[-3])
        data=(FILES/f'coverage-{case.key}.log').read_text().splitlines()
        total=len(list(options[name].legal()))
        check(not finish_now(options[name]) and audit(options[name],(*seq,name))==total)
        check(data[0]==f'AUDIT 7x7 stock=5 target=P2 turns=26 sign=-1 total={total} prefix={case.encoded()},')
        check(data[-1]==f'COVERED {total}/{total} missing=' and len(data)==total+2)
        print(name,'prevents P2 through ply 60 against all',total,'moves.',n,'checked records.')
        answers[name]=['no','',row[-2],n]
    check(answers.keys()==options.keys())
    print('Opening',PREFIX)
    print('P2 wins by ply 60 after 63 of 66 legal P1 moves.',count,'verified records in the positive search.')
    print('P1 can prevent a forced P2 win through that deadline with exactly',', '.join(escapes)+'.')
    print('These results do not determine the eventual winner after any of those three choices.')
    return [[PREFIX,m,*answers[m]] for m in sorted(options)]

def main():
    a=ArgumentParser(description=__doc__)
    a.add_argument('--csv',type=Path)
    a.add_argument('--rebuild',action='store_true')
    a.add_argument('--folder',type=Path,default=Path('build'))
    opt=a.parse_args()
    rows=classification(opt.rebuild,opt.folder)
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n');w.writerow('opening P1 P2_forces_by_60 P2_response source record'.split());w.writerows(rows)

if __name__=='__main__':main()
