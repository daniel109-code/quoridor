#!/usr/bin/env python3
"""Check sparse draw files and reuse of work buffers across checkpoints."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import resource
import subprocess as sp
from boundary import check_root
from article import read

def compare(folder,case):
    bin=folder/'sweep'
    ref=folder/'threshold'
    w,h,k=case
    fixture=sp.check_output([ref,*map(str,case),'1'],stderr=sp.DEVNULL)
    with TemporaryDirectory() as work:
        root=Path(work)
        expect=root/'reference.wdl'
        expect.write_bytes(fixture)
        earlier=None
        def run(cache,start,format,mode,columns,slots,runs=0):
            env=dict(os.environ,Q_SPARSE=str(format),Q_RUNS=str(runs),Q_HUGE=str(slots%2),
                     Q_REUSE_MIB='32',OMP_WAIT_POLICY='PASSIVE',GOMP_SPINCOUNT='5',
                     Q_OPENING_TABLE=str(root/'current.op1'))
            args=[w,h,k,2,cache,1,3,mode,columns,4,start,-1,slots%5,-1,2,slots]
            return sp.run([bin,*map(str,args)],env=env,capture_output=True)
        modes=((0,1,'dual',0),(1,0,'dual',0),(1,1,'audit',0),(1,1,'dual',12))
        damaged=0
        for j,(initial,final,mode,columns) in enumerate(modes*3):
            use,new=[(0,0),(1,0),(0,1)][j//4]
            store=root/str(j)
            stop=min(2*k,3)
            first=run(store,stop,initial,'dual',columns,j%4,use)
            if first.returncode or b'checkpoint after layer' not in first.stderr:
                raise RuntimeError(first.stderr.decode())
            if initial:
                files=[]
                for path in store.glob('*.zst'):
                    with path.open('rb') as f:
                        if int.from_bytes(f.read(8),'little')>>61&1:files.append(path)
                assert files
                if j==1:
                    # Damaging a checksum must never produce a solution. Restore
                    # the original bytes and resume from the last good block.
                    file=min(files,key=lambda p:int(p.stem.split('_')[1]))
                    data=file.read_bytes()
                    file.write_bytes(data[:-1]+bytes([data[-1]^1]))
                    check=run(store,0,final,mode,columns,1)
                    if not check.returncode or not (b'checksum' in check.stderr or b'chunk' in check.stderr):
                        raise AssertionError((file,check.returncode,check.stderr[-400:]))
                    file.write_bytes(data)
            if use:
                flagged=[]
                for path in store.glob('*.zst'):
                    with path.open('rb') as f:
                        if int.from_bytes(f.read(8),'little')>>60&1:flagged.append(path)
                if flagged and j==4:
                    file=max(flagged,key=lambda p:p.stat().st_size)
                    raw=file.read_bytes()
                    data=bytearray(raw)
                    data[7]^=16
                    for changed in [data,raw[:-1]+bytes([raw[-1]^1]),raw+b'\xff']:
                        file.write_bytes(changed)
                        check=run(store,0,final,mode,columns,1,new)
                        if not check.returncode:
                            raise AssertionError((file,check.returncode,check.stderr[-400:]))
                        file.write_bytes(raw)
                        damaged+=1
                elif case[0]*case[1]>=25:
                    assert flagged
            last=run(store,0,final,mode,columns,3-j%4,new)
            if last.returncode:raise RuntimeError(last.stderr.decode())
            current=root/'current.wdl'
            current.write_bytes(last.stdout)
            assert read(current,case)==read(expect,case)
            data=current.with_suffix('.op1')
            check_root(data,current,False)
            raw=data.read_bytes()
            if earlier is not None:assert raw==earlier
            earlier=raw
            print('PASS',*case,initial,final,mode,columns,"runs",use,new,flush=True)
    return 12,damaged

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--large',action='store_true')
    ns=parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    cases=[(4,3,3),(3,5,4),(5,5,2)]
    if ns.large:cases+=[(6,6,2),(7,5,2),(4,5,3)]
    totals,damaged=zip(*(compare(ns.bin,c) for c in cases))
    print(sum(totals),'resumed searches matched,',len(cases),'damaged residuals and',sum(damaged),'damaged run-filtered blocks rejected')

if __name__=='__main__':main()
