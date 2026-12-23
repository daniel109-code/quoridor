#!/usr/bin/env python3
"""Regenerate a branch, check its raw digest and retain just its reachable proof."""
import argparse, re, hashlib, subprocess as sp, tempfile, shutil
from pathlib import Path
from branches import inventory
from seven import check

def freeze(e,folder,checker,reducer,archive):
    dest=archive/f'{e.key}.live.qb.zst'
    summary=Path('results',f'verify-{e.key}.live.log')
    check(not dest.exists(),dest)
    with tempfile.TemporaryDirectory(dir=archive) as tmp:
        tmp=Path(tmp)
        raw,idx,out=[tmp/k for k in ('raw.zst','marked','clean.zst')]
        # Check disk availability against the actual compressed stream.
        # The raw frame size is a poor estimate for repeated short claims.
        original=Path('results',f'verify-{e.key}.log').read_text()
        records=int(re.search(r'\brecords=(\d+)\b',original)[1])
        reserve=384*2**20
        check(shutil.disk_usage(tmp).free>reserve+64*2**20+records//8,'low space')
        print('Replaying',e.key,flush=True)
        digest=hashlib.sha256()
        with e.solver(folder) as solver,sp.Popen(['zstd','-q','-1','-o',raw],stdin=sp.PIPE) as z:
            for idx_chunk,chunk in enumerate(iter(lambda:solver.stdout.read(1024*1024),b'')):
                if idx_chunk%32==0:
                    check(shutil.disk_usage(tmp).free>reserve+records//8,'low space during replay')
                z.stdin.write(chunk)
                digest.update(chunk)
            z.stdin.close();solver.stdout.close()
            check(solver.wait()==z.wait()==0)
        check(digest.hexdigest()==e.digest(),'replay digest differs',e.key)
        check(shutil.disk_usage(tmp).free>reserve+raw.stat().st_size+records//8,'low space for reduced proof')
        with sp.Popen(['zstd','-qdc',raw],stdout=sp.PIPE) as src:
            sp.run([reducer,'mark',idx],stdin=src.stdout,check=True)
            src.stdout.close();check(src.wait()==0)
        with sp.Popen(['zstd','-qdc',raw],stdout=sp.PIPE) as src,sp.Popen([reducer,'copy',idx],stdin=src.stdout,stdout=sp.PIPE) as keep:
            src.stdout.close()
            sp.run(['zstd','-q','-6','-o',out],stdin=keep.stdout,check=True)
            keep.stdout.close();check(keep.wait()==src.wait()==0)
        with sp.Popen(['zstd','-qdc',out],stdout=sp.PIPE) as src:
            verdict=sp.run([checker],stdin=src.stdout,stdout=sp.PIPE,check=True)
            src.stdout.close();check(src.wait()==0)
        check(re.fullmatch(e.expected(),verdict.stdout.decode().strip()),verdict.stdout)
        out.replace(dest)
        summary.write_bytes(verdict.stdout)
        print(dest,dest.stat().st_size,verdict.stdout.decode().strip(),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--folder',type=Path,default=Path('build/seven'))
    p.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    p.add_argument('--reduce',type=Path,default=Path('build/reduce'))
    p.add_argument('--archive',type=Path,default=Path('certificates'))
    p.add_argument('key',nargs='+',choices=[e.key for e in inventory])
    o=p.parse_args()
    for k in o.key:
        e,=[e for e in inventory if e.key==k]
        freeze(e,o.folder,o.verify,o.reduce,o.archive)
