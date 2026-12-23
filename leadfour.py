#!/usr/bin/env python3
"""Regenerate and check the four-wall lead bounds with bounded memory."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

# side: target, optimal duration, minimum lead
GAMES = {6:(1,31,2), 7:(2,42,3), 8:(1,45,1), 9:(2,46,1)}


def test_stream(path,check,expected,ordinary=False):
    """Feed the checker a decompresser stream, including its validated header."""
    sig=sha256()
    with sp.Popen(['zstd','-qdc',path],stdout=sp.PIPE) as unzip, \
         sp.Popen([check],stdin=sp.PIPE,stdout=sp.PIPE) as verifier:
        header=unzip.stdout.readline()
        if not header.startswith(b'QP11 '):raise ValueError('missing QP11 header')
        if ordinary:
            header=header.rsplit(b' ',1)[0].replace(b'QP11',b'QP6')+b'\n'
        verifier.stdin.write(header)
        sig.update(header)
        while block:=unzip.stdout.read(1<<18):
            sig.update(block)
            verifier.stdin.write(block)
        verifier.stdin.close()
        receipt=verifier.stdout.read().decode().strip()
        if unzip.wait()!=0 or verifier.wait()!=0 or not receipt.startswith(expected):
            raise ValueError(f'wrong verdict {receipt!r} for {path}')
    return receipt,sig.hexdigest()


def generate(folder,key,n,who,t,level,positive,save,checker):
    args=[folder/'replies','lead',*map(str,(n,n,4,level,who,(t+1)//2)),
          '--bits','19','--slots','32','--hints',Path('hints',key+'.hints')]
    if positive:args+=['--positive']
    with TemporaryDirectory() as d:
        path=Path(d)/'raw.zst'
        mark=Path(d)/'index'
        with sp.Popen(args,stdout=sp.PIPE) as search:
            sp.run(['zstd','-q','-1','-o',path],stdin=search.stdout,check=True)
            if search.wait()!=0:raise ValueError(f'search failed {key}')
        receipt,digest=test_stream(path,checker,prefix(n,who,t,level,positive))
        if save is not None:
            save.mkdir(exist_ok=True,parents=True)
            out=save/(key+'.qb.zst')
            with sp.Popen(['zstd','-qdc',path],stdout=sp.PIPE) as src:
                sp.run([folder/'reduce','mark',mark],stdin=src.stdout,check=True)
                if src.wait()!=0:raise ValueError('damaged input')
            with sp.Popen(['zstd','-qdc',path],stdout=sp.PIPE) as src, \
                 sp.Popen([folder/'reduce','copy',mark],stdin=src.stdout,stdout=sp.PIPE) as pruned:
                sp.run(['zstd','-q','-3','-f','-o',out],stdin=pruned.stdout,check=True)
                if src.wait()!=0 or pruned.wait()!=0:raise ValueError('reduction failed')
            path=out
            print(test_stream(path,checker,prefix(n,who,t,level,positive))[0],flush=True)
        if positive:
            expected=f'ACCEPT {n}x{n} stock=4 target=P{who} plies={t} WIN records='
            print(test_stream(path,checker,expected,True)[0],flush=True)
    return receipt,digest


def prefix(n,who,t,level,positive):
    kind='WIN' if positive else 'NO_WIN_WITHIN_BOUND'
    return f'ACCEPT_LEAD {n}x{n} stock=4 target=P{who} lead={level} plies={t} {kind} records='


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sides',type=int,nargs='*')
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--save',type=Path,help='write compact graphs here')
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--rerun',action='store_true',help='fresh search and verify')
    parser.add_argument('--record',action='store_true',help='write fresh raw receipts and digests')
    parser.add_argument('--verify',type=Path,help='checker to use with a new search')
    args=parser.parse_args()
    regen=args.rerun or args.record or args.save is not None
    checker=args.verify or args.bin/'verify'
    rows=[]
    with open('outcomes.csv') as t:
        ordinary={int(r['width']):(r['winner'],r['exact_plies']) for r in csv.DictReader(t)
                  if r['width']==r['height'] and r['walls_each']=='4'}
    for n in args.sides or sorted(GAMES):
        who,t,lead=GAMES[n]
        if ordinary[n]!=(f'P{who}',str(t)):raise ValueError('unmatched unrestricted optimum')
        for level in range(max(lead-1,0),lead+1):
            win=level==lead
            key=f'lead-{n}-4-{level}'
            target=Path('results',key+'.log')
            digest=Path('results',key+'.raw.sha256')
            if regen:
                verdict,sig=generate(args.bin,key,n,who,t,level,win,args.save,checker)
                if args.record:
                    target.write_text(verdict+'\n')
                    digest.write_text(sig+'  -\n')
                if target.read_text().strip()!=verdict or digest.read_text().split()[0]!=sig:
                    raise ValueError('different receipt or raw file for '+key)
            line=target.read_text().strip()
            stamp=digest.read_text().split()[0]
            expect=prefix(n,who,t,level,win)
            if not line.startswith(expect) or len(bytes.fromhex(stamp))!=32:
                raise ValueError(f'unexpected receipt {line}')
            print(line,flush=True)
            rows.append([n,4,who,t,lead,level,'WIN' if win else 'NO_WIN_WITHIN_BOUND',
                         int(line[len(expect):]),target,stamp])
    if args.csv:
        with args.csv.open('w') as stream:
            out=csv.writer(stream,lineterminator='\n')
            out.writerow('side stock_each target optimal_plies minimum_lead tested_lead claim records receipt sha256'.split())
            out.writerows(rows)

if __name__=='__main__':
    main()
