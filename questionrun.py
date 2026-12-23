#!/usr/bin/env python3
"""Share checked search work across a list of positions on 7x7."""
import argparse, csv, hashlib, subprocess as sp, re
from collections import Counter
from pathlib import Path
from shlex import join
from first_reuse import requests,read_transcript
from seven_order import play,check

def select(file,ply,walls,low,high):
    choices={}
    if file.suffix in ('.needs','.lines'):
        for row in file.read_text().splitlines():
            line=tuple(row.split())
            s=play(line)
            if len(line) in ply and len(s.walls) in walls:
                check(s.who==1 and s.stock[1]<=5)
                choices.setdefault(s.normal(),line)
        return list(choices.values())[low:high]
    for row in csv.DictReader(open(file)):
        if int(row['target_ply'])!=60:continue
        base=tuple(row['prefix'].split())
        if len(base)+1 not in ply or int(row['P1_walls']) not in walls:continue
        for act in row['P1_next'].split():
            line=(*base,act)
            state=play(line)
            check(state.who and state.stock[1]==5 and state.stock[0]+int(row['P1_walls'])==5)
            choices.setdefault(state.normal(),line)
    return list(choices.values())[low:high]

def solve(opt,keys):
    stem=f'7-7-5-60.list-{opt.name}'
    base='scratch/'+stem
    raw='results/'+stem
    stats=Path('results/stream-'+stem+'.log')
    cover=Path('results/map-'+stem+'.log')
    report=Path('results/verify-'+stem+'.log')
    proof=Path('results/proof-'+stem+'.raw.sha256')
    check(not stats.exists() and not cover.exists(),stem)
    query=Path(base+'.ql')
    requests(query,keys)
    Path(base+'.lines').write_text(''.join(' '.join(t)+'\n' for t in keys))
    print(len(keys),'requested by ply',dict(Counter(len(s) for s in keys)),'file SHA256',hashlib.sha256(query.read_bytes()).hexdigest(),flush=True)
    cmd=[str(opt.engine),'7','7','5','2','30','30','--bits',str(opt.bits),'--slots',str(opt.slots)]
    cmd+='--order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --positive --loop --escape 25000'.split()
    if opt.fence:cmd+=["--fence",str(opt.fence)]
    if opt.hints:cmd+=['--hints',str(opt.hints)]
    if opt.scatter:cmd+=['--scatter']
    if opt.prime:cmd+=['--prime',str(opt.prime)]
    cmd+=['--positions',str(query),'--limit',str(opt.limit),'--stats','--write-hints',base+'.hints','--hint-cost','650','--proof','-']
    Path(base+'.cmd').write_text(join(cmd)+'\n')
    with stats.open('wb') as stream,cover.open('wb') as notices,report.open('wb') as verdict,proof.open('wb') as signature:
        solver=sp.Popen(cmd,stdout=sp.PIPE,stderr=stream)
        sha=sp.Popen(['sha256sum'],stdin=sp.PIPE,stdout=signature)
        dup=sp.Popen(['tee','/dev/fd/'+str(sha.stdin.fileno())],stdin=solver.stdout,stdout=sp.PIPE,pass_fds=(sha.stdin.fileno(),))
        sha.stdin.close()
        solver.stdout.close()
        verify=sp.Popen([opt.verify,'--lookup',query],stdin=dup.stdout,stdout=verdict,stderr=notices)
        dup.stdout.close()
        codes=(verify.wait(),dup.wait(),solver.wait(),sha.wait())
    check(codes==(3,0,3,0),codes)
    check(re.fullmatch(r'INCOMPLETE records=\d+\n',report.read_text()))
    hits=list(read_transcript(cover,keys,complete=True))
    saved={line for line,*_ in hits}
    log=stats.read_text()
    closed={int(i) for i in re.findall(r'^QUESTION (\d+) solved',log,re.M)}
    check(all(keys[i] in saved for i in closed))
    print('Solver',len(closed),'independent check',len(saved),'extra',len(saved)-len(closed),flush=True)
    print(re.search(r'^POSITIONS .*',log,re.M)[0])
    Path(base+'.needs').write_text(''.join(' '.join(t)+'\n' for t in keys if t not in saved))
    print('Still open',len(keys)-len(saved))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('name')
    p.add_argument('--ply',nargs='+',type=int,required=True)
    p.add_argument('--walls',nargs='+',type=int,required=True)
    p.add_argument('--limit',type=int,default=125000)
    p.add_argument('--first',type=int,default=0)
    p.add_argument('--last',type=int)
    p.add_argument('--fence',type=int,default=0)
    p.add_argument('--bits',type=int,default=18)
    p.add_argument('--slots',type=int,default=32)
    p.add_argument('--hints',type=Path)
    p.add_argument('--scatter',action='store_true')
    p.add_argument('--prime',type=int,default=0)
    p.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    p.add_argument('--verify',type=Path,default=Path('build/verify'))
    opt=p.parse_args()
    keys=select(opt.file,opt.ply,opt.walls,opt.first,opt.last)
    check(keys and re.fullmatch('[a-z0-9-]+',opt.name))
    solve(opt,keys)
if __name__=='__main__':main()
