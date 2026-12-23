#!/usr/bin/env python3
"""Save and independently check a set of wins or defenses from a list of 7x7 histories.

Each compressed file contains only those claims that support a checked
answer. A checker treats the set as incomplete until its own queries pass.
"""
from pathlib import Path
import subprocess as sp
from shlex import join
import re, shutil, tempfile, argparse, hashlib
from first_reuse import requests,read_transcript
from seven_order import play,check
from extensions import request_lines

def measure(blob,keys,verifier,*,target=60,sign=1):
    with tempfile.TemporaryDirectory() as work:
        query=Path(work)/'subgames'
        report=Path(work)/'matches'
        requests(query,keys,target,sign=sign)
        with report.open('wb') as messages, sp.Popen(['zstd','-qdc',blob],stdout=sp.PIPE) as unzip:
            verdict=sp.run([verifier,'--lookup',query],stdin=unzip.stdout,stdout=sp.PIPE,stderr=messages)
            unzip.stdout.close()
            check(unzip.wait()==0 and verdict.returncode==3,'rejected',blob,report.read_text()[-160:])
        match=re.fullmatch(rb'INCOMPLETE records=([0-9]+)\n',verdict.stdout)
        check(match,verdict.stdout[-160:])
        entries=list(read_transcript(report,keys,target,complete=True,sign=sign))
        n=int(match[1])
        check(all(0<idx<=n for _,_,_,idx,_ in entries))
        return entries,n

def compress(raw,ids,mask,compact,reducer):
    with sp.Popen(['zstd','-qdc',raw],stdout=sp.PIPE) as unzip:
        sp.run([reducer,'mark-set',mask,ids],stdin=unzip.stdout,check=True)
        unzip.stdout.close()
        check(unzip.wait()==0)
    with sp.Popen(['zstd','-qdc',raw],stdout=sp.PIPE) as unzip:
        copy=sp.Popen([reducer,'copy-set',mask],stdin=unzip.stdout,stdout=sp.PIPE)
        unzip.stdout.close()
        sp.run(['zstd','-q','-6','-o',compact],stdin=copy.stdout,check=True)
        copy.stdout.close()
        check(copy.wait()==unzip.wait()==0)

def save(opt,name,keys):
    stem=opt.folder/name
    base=Path('scratch',name)
    blob=Path(str(stem)+'.qb.zst')
    info=Path(str(stem)+'.lines')
    proof=Path(str(stem)+'.sha256')
    missing=Path(str(base)+'.needs')
    check(not blob.exists() and not info.exists() and not missing.exists(),name)
    check(len(set(keys))==len(keys) and keys)
    for k in keys:check(play(k).who==len(k)%2)
    query=Path(str(base)+'.ql')
    sign=-1 if opt.deny else 1
    requests(query,keys,opt.target,sign=sign)
    Path(str(base)+'.lines').write_text(''.join(' '.join(t)+'\n' for t in keys))
    turns=str((opt.target+1)//2)
    cmd=[str(opt.engine),'7','7','5',str(2-opt.target%2),turns,turns,'--bits',str(opt.bits),'--slots',str(opt.slots)]
    cmd+='--order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --scatter'.split()
    if not opt.deny:cmd+=['--positive','--loop','--escape','25000']
    if opt.hints:cmd+=['--hints',str(opt.hints)]
    if opt.fence:cmd+=['--fence',str(opt.fence)]
    if opt.prime:cmd+=['--prime',str(opt.prime)]
    cmd+=['--positions',str(query),'--limit',str(opt.limit),'--stats','--write-hints',str(base)+'.hints','--hint-cost','450','--proof','-']
    Path(str(base)+'.cmd').write_text(join(cmd)+'\n')
    print('Starting',name,len(keys),'positions',flush=True)
    with tempfile.TemporaryDirectory(dir='scratch') as work:
        temp=Path(work)
        raw=temp/'original.zst'
        ids=temp/'ids'
        mask=temp/'mask'
        compact=temp/'live.zst'
        log=Path(str(base)+'.log')
        with log.open('wb') as stream,sp.Popen(cmd,stdout=sp.PIPE,stderr=stream) as solver:
            sp.run(['zstd','-q','-1','-o',raw],stdin=solver.stdout,check=True)
            solver.stdout.close()
            check(solver.wait()==3,log)
        print(re.search(r'^POSITIONS .*',log.read_text(),re.M)[0],flush=True)
        found,count=measure(raw,keys,opt.verify,target=opt.target,sign=sign)
        valid={t for t,*_ in found}
        good=[t for t in keys if t in valid]
        if good:
            ids.write_text(' '.join(map(str,sorted({n for _,_,_,n,_ in found})))+'\n')
            compress(raw,ids,mask,compact,opt.reduce)
            seen,num=measure(compact,good,opt.verify,target=opt.target,sign=sign)
            check(len(seen)==len(good)==len(found) and num<=count)
            compact.replace(blob)
            info.write_text(''.join(' '.join(t)+'\n' for t in good))
            with blob.open('rb') as f:proof.write_text(hashlib.file_digest(f,'sha256').hexdigest()+'  '+blob.name+'\n')
            print('Checked',name,len(good),'of',len(keys),'records',num,'of',count,'bytes',blob.stat().st_size,flush=True)
        missing.write_text(''.join(' '.join(t)+'\n' for t in keys if t not in valid))
        return len(good)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('label')
    p.add_argument('--folder',type=Path)
    p.add_argument('--deny',action='store_true',help='prove that the target cannot force a win through the requested turn')
    p.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    p.add_argument('--verify',type=Path,default=Path('build/verify'))
    p.add_argument('--reduce',type=Path,default=Path('build/reduce'))
    p.add_argument('--bits',type=int,default=18)
    p.add_argument('--slots',type=int,default=32)
    p.add_argument('--fence',type=int,default=13)
    p.add_argument('--hints',type=Path)
    p.add_argument('--prime',type=int,default=0)
    p.add_argument('--target',type=int,default=60,help='deadline in plies, odd for P1 and even for P2')
    p.add_argument('--limit',type=int,default=900000)
    p.add_argument('--size',type=int,default=40)
    p.add_argument('--first',type=int,default=0)
    p.add_argument('--last',type=int)
    p.add_argument('--reserve',type=int,default=2600,help='pause a batch below this many MiB free')
    opt=p.parse_args()
    check(0<opt.target<=180 and opt.size>=1 and opt.limit>0)
    check(opt.target%2==0 or opt.folder is not None,'use a separate --folder for P1')
    if opt.folder is None:opt.folder=Path('certificates/deny-60' if opt.deny else 'certificates/three-60')
    opt.folder.mkdir(exist_ok=True,parents=True)
    keys=list(request_lines(opt.input))
    count=made=0
    for i,base in enumerate(range(0,len(keys),opt.size)):
        if i<opt.first or opt.last is not None and i>=opt.last:continue
        if shutil.disk_usage('scratch').free<opt.reserve*1024*1024:
            print('Check disk space before group',i);raise SystemExit(75)
        part=keys[base:base+opt.size]
        made+=save(opt,f'{opt.label}-{i:03d}',part)
        count+=len(part)
    print('Checked groups',made,'of',count,flush=True)
if __name__=='__main__':main()
