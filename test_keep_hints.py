#!/usr/bin/env python3
"""Check that retaining only consulted hints reproduces the same proof."""
import argparse,hashlib,subprocess as sp,tempfile
from pathlib import Path
from seven import check

def check_one(engine,verify,tmp,player,d,flags):
    key=f'{player}-{d}'
    base=[engine,'7','7','2',str(player),str(d),str(d),*flags.split(),'--bits','14','--slots','16','--proof','-']
    def prove(*options):
        result=sp.run(base+list(options),capture_output=True,check=True)
        status=sp.run([verify],input=result.stdout,capture_output=True,check=True)
        check(status.stdout.startswith(b'ACCEPT 7x7'))
        return result.stdout
    raw=tmp/(key+'.raw')
    old=tmp/(key+'.input')
    tiny=tmp/(key+'.thin')
    again=tmp/(key+'.again')
    prove('--write-hints',raw,'--hint-cost','1')
    lines=raw.read_text().splitlines()
    check(lines)
    old.write_text('0 0 1 4\n'+'\n'.join(lines+lines)+'\n')
    larger=prove('--hints',old,'--keep-hints',tiny)
    smaller=prove('--hints',tiny,'--keep-hints',again)
    check(larger==smaller and tiny.read_bytes()==again.read_bytes())
    used=tiny.read_text().splitlines()
    check(used and set(used)<=set(lines) and len(used)==len(set(used)))
    print(engine.name,key,'recorded',len(lines),'kept',len(used),'proof bytes',len(smaller),'SHA256',hashlib.sha256(smaller).hexdigest())
    # No hints, including an empty file, should have identical output.
    empty=tmp/(key+'.empty')
    result=prove('--keep-hints',empty)
    check(empty.read_bytes()==b'' and result==prove('--hints',empty))
    # Never overwrite an existing destination.
    rejected=sp.run(base+['--keep-hints',old],capture_output=True,cwd=tmp)
    check(rejected.returncode!=0 and old.read_text().splitlines()[0]=='0 0 1 4')

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--bin',type=Path,default=Path('build/seven'))
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    opt=arg.parse_args()
    for name in ['stream','streamwide']:
        for player,d,flags in [(2,11,'--positive --order --shift'),(1,8,'--order'),(2,7,'--narrow 4 --pivot-last 9')]:
            with tempfile.TemporaryDirectory() as work:
                check_one((opt.bin/name).resolve(),opt.verify,Path(work),player,d,flags)
    print('All six proof streams identical. Empty files handled and existing files preserved.')
if __name__=='__main__':main()
