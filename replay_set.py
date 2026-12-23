#!/usr/bin/env python3
"""Replay a group of proof searches with only the move suggestions they used.

The small recipe supplies legal queries and search-order hints. A full
checker pass is still required. No recipe includes a trusted evaluation.
"""
from pathlib import Path
import argparse, csv, hashlib, json, os, re, subprocess as sp, tempfile, shutil
from extensions import request_lines
from seven_order import check,play
from first_reuse import requests,read_transcript

def make_cmd(engine,params,query,hints):
    p=params
    for name in ('bits','slots','fence','limit','target','sign'):
        check(type(p[name]) is int)
    check(12<=p['bits']<=24 and 1<=p['slots']<=512 and p['sign'] in (-1,1))
    check(1<=p['target']<=180 and 0<=p['fence']<128 and p['limit']>0)
    if p.get('cycles'):
        check(p['cycles'] is True and p['sign']==-1)
        engine=Path(engine).with_name('cyclic')
    defense=p.get('defense')
    if 'defense' in p:
        check(defense in ('direct','reply') and p['sign']==-1 and not p.get('cycles') and p['fence']==0)
        if Path(engine).name=='streamwide':engine=Path(engine).with_name('stream')
    d=str((p['target']+1)//2)
    stock=p.get('stock',5)
    check(type(stock) is int and 0<=stock<=10)
    cmd=[str(engine),'7','7',str(stock),str(2-p['target']%2),d,d,'--bits',str(p['bits']),'--slots',str(p['slots'])]
    if defense:
        cmd+='--trim --narrow 16 --sibling --miss 18 --bulk 1 --exclude --bridge 7 --plan 1 --mix 40 --reuse-wall 7 --relay 15 --colors 7 --refuge 15 --all-prior 15 --ahead 8 --threshold 9 --quick 7 --setup 2 --setup-last 8 --pivot-last 9'.split()
        cmd+='--preempt 3 --sprint 4 --pool 15 --slack 2 --pace 900 --march 3 --march-first 1 --march-gap 3 --scout 4 --spread-limit 32 --top 4 --scatter'.split()
        if defense=='direct':cmd+='--burst 8500 --scout-ply 0'.split()
        else:cmd+='--scout-first 1 --burst 37500 --scout-ply 2'.split()
    else:
        cmd+='--order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --scatter'.split()
    if p['sign']==1:cmd+=['--positive','--loop','--escape','25000']
    if p.get('cycles'):cmd+=['--loop']
    if 'defer_mib' in p:
        check(type(p['defer_mib']) is int and 1<=p['defer_mib']<=1024)
        cmd+=['--defer-mib',str(p['defer_mib'])]
    if hints:cmd+=['--hints',str(hints)]
    if p.get('prime'):
        check(type(p['prime']) is int and 2<=p['prime']<=100000)
        cmd+=['--prime',str(p['prime'])]
    if p['fence']:cmd+=['--fence',str(p['fence'])]
    cmd+=['--positions',str(query),'--limit',str(p['limit']),'--stats','--proof','-']
    return cmd

def run(opt,folder,*,save=False):
    recipe=folder/'recipe.json'
    if save:
        check(not folder.exists(),'destination exists',folder)
        folder.mkdir(parents=True)
        keys=list(request_lines(opt.input))
        p={name:getattr(opt,name) for name in ('target','sign','limit','bits','slots','fence')}
        if getattr(opt,'stock',5)!=5:p['stock']=opt.stock
        if getattr(opt,'cycles',False):p['cycles']=True
        if getattr(opt,'defense',None):p['defense']=opt.defense
        if getattr(opt,'prime',0):p['prime']=opt.prime
        if getattr(opt,'defer_mib',0):p['defer_mib']=opt.defer_mib
        (folder/'games.lines').write_text(''.join(' '.join(t)+'\n' for t in keys))
    else:
        p=json.loads(recipe.read_text())
        keys=list(request_lines(folder/'games.lines'))
    check(keys and len(keys)==len(set(keys)))
    stock=p.get('stock',5)
    check(type(stock) is int and 0<=stock<=10)
    for k in keys:check(play(k,stock=stock).who==len(k)%2)
    print(folder,'generate' if save else 'replay',len(keys),'games',flush=True)
    with tempfile.TemporaryDirectory() as work:
        base=Path(work)
        query=base/'games.ql'
        report=base/'found'
        verdict=base/'verdict'
        digest=base/'digest'
        thin=base/'thin.hints'
        requests(query,keys,p['target'],sign=p['sign'],stock=stock)
        if save:hints=opt.hints
        else:
            with thin.open('wb') as out:
                sp.run(['zstd','-qdc',folder/'thin.hints.zst'],stdout=out,check=True)
            hints=thin
        cmd=make_cmd(opt.engine,p,query,hints)
        if save:
            cmd+=['--keep-hints',str(thin)]
            if getattr(opt,'learn',None):cmd+=['--write-hints',str(opt.learn),'--hint-cost','450']
        log=folder/'search.log' if save else base/'replay.log'
        with log.open('wb') as stream, report.open('wb') as notices, verdict.open('wb') as summary, digest.open('wb') as signature:
            solver=sp.Popen(cmd,stdout=sp.PIPE,stderr=stream)
            sha=sp.Popen(['sha256sum'],stdin=sp.PIPE,stdout=signature)
            fd=sha.stdin.fileno()
            tee=sp.Popen(['tee',f'/dev/fd/{fd}'],stdin=solver.stdout,stdout=sp.PIPE,pass_fds=(fd,))
            solver.stdout.close()
            sha.stdin.close()
            checker=sp.Popen([opt.verify,'--lookup',query],stdin=tee.stdout,stdout=summary,stderr=notices)
            tee.stdout.close()
            codes=checker.wait(),tee.wait(),solver.wait(),sha.wait()
        check(codes==(3,0,3,0),codes,notices.name,log.read_text()[-240:])
        hit=re.fullmatch(r'INCOMPLETE records=([0-9]+)\n',verdict.read_text())
        check(hit,verdict.read_text())
        n=int(hit[1])
        entries=list(read_transcript(report,keys,p['target'],complete=True,sign=p['sign'],stock=stock))
        check(all(0<j<=n for _,_,_,j,_ in entries))
        saved={line for line,*_ in entries}
        content=log.read_text()
        closed={int(i) for i in re.findall(r'^QUESTION (\d+) solved',content,re.M)}
        check(all(keys[i] in saved for i in closed))
        digest_text=digest.read_text().split()[0]
        check(re.fullmatch('[0-9a-f]{64}',digest_text))
        raw=re.search(r'^POSITIONS .*',content,re.M)[0]
        sizes=thin.stat().st_size
        print(raw,'confirmed',len(saved),'claims',n,'SHA256',digest_text,flush=True)
        proof={'sha256':digest_text,'records':n,'result':raw,'answers':len(saved),'used_bytes':sizes}
        if save:
            sp.run(['zstd','-q','-9',thin,'-o',folder/'thin.hints.zst'],check=True)
            shutil.copyfile(report,folder/'matches.log')
            (folder/'open.needs').write_text(''.join(' '.join(s)+'\n' for s in keys if s not in saved))
            before=hints.stat().st_size if hints else 0
            print('Input bytes',before,'used',sizes,'compressed',(folder/'thin.hints.zst').stat().st_size,flush=True)
            recipe.write_text(json.dumps({**p,**proof},sort_keys=True,indent=2)+'\n')
        else:
            for field,value in proof.items():check(value==p[field],field,value,p[field])
            check(report.read_bytes()==(folder/'matches.log').read_bytes(),'checked results changed')
            print('Matched the original proof digest and all query results.',flush=True)
        return [(k,m,recipe,j,d) for k,m,_,j,d in entries],n

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('folder',nargs='+',type=Path)
    arg.add_argument('--input',type=Path,help='generate a new recipe for these histories')
    arg.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--hints',type=Path)
    arg.add_argument('--learn',type=Path)
    arg.add_argument('--stock',type=int,default=5,help='initial walls per player')
    arg.add_argument('--defense',choices=['direct','reply'],help='restricted defense with wall probes now or two plies later. Requires --sign -1 --fence 0')
    arg.add_argument('--cycles',action='store_true',help='allow checked repetition cuts on a denial')
    arg.add_argument('--defer-mib',type=int,default=0,help='buffer claims until a query uses them or the buffer fills')
    for name,value in [('bits',19),('slots',40),('target',60),('sign',1),('fence',13),('limit',1185000),('prime',0)]:
        arg.add_argument('--'+name,default=value,type=int)
    opt=arg.parse_args()
    check(not opt.input or len(opt.folder)==1)
    for folder in opt.folder:run(opt,folder,save=bool(opt.input))
if __name__=='__main__':main()
