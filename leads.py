#!/usr/bin/env python3
"""Check or reproduce minimal wall leads for optimal play on square boards."""
from argparse import ArgumentParser
import csv
from hashlib import sha256
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory
from replay import parse, replay


def call(args, data=None):
    return sp.check_output(args, input=data)


def read(path):
    return call(['zstd','-qdc',path])


def reduce(folder, raw):
    with TemporaryDirectory() as tmp:
        mark = Path(tmp)/'index'
        call([folder/'reduce','mark',mark],raw)
        return call([folder/'reduce','copy',mark],raw)


def games():
    with open('outcomes.csv') as table:
        for row in csv.DictReader(table):
            side,height,count = map(int,[row[key] for key in ('width','height','walls_each')])
            if not(side==height and 6<=side<=9 and count in (1,2,3)):
                continue
            lead = 0 if count<3 else 2 if side<=7 else 1
            yield side,count,int(row['winner'][1:]),int(row['exact_plies']),lead


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('--save',action='store_true',help='write new certificates and lines')
    parser.add_argument('--rerun',action='store_true',help='regenerate all certificates and compare')
    parser.add_argument('--csv',type=Path)
    args = parser.parse_args()
    folder = args.bin
    if args.save:
        Path('lead-lines').mkdir(exist_ok=True)
        Path('certificates').mkdir(exist_ok=True)
    records = []
    for side,count,winner,plies,lead in games():
        game = f'{side}-{count}'
        for level in range(max(lead-1,0),lead+1):
            win = level==lead
            kind = 'WIN' if win else 'NO_WIN_WITHIN_BOUND'
            expected = (f'ACCEPT_LEAD {side}x{side} stock={count} target=P{winner} '
                        f'lead={level} plies={plies} {kind} records=')
            proof = Path('certificates',f'lead-{game}-{level}.qb.zst')
            if args.save or args.rerun:
                command = [folder/'replies','lead',*map(str,(side,side,count,level,winner,(plies+1)//2)),
                           '--bits','18','--slots','24','--limit','8000000']
                if win: command.append('--positive')
                full = call(command)
                if not call([folder/'verify'],full).decode().startswith(expected):
                    raise ValueError(f'wrong proof for {game}')
                compressed = reduce(folder, full)
                if args.save:
                    proof.write_bytes(call(['zstd','-q','-3','-c'],compressed))
                if read(proof)!=compressed:
                    raise ValueError(f'different proof for {game}')
            graph = read(proof)
            receipt = call([folder/'verify'],graph).decode().strip()
            if not receipt.startswith(expected):
                raise ValueError(f'wrong receipt {receipt}')
            print(receipt,flush=True)
            line = ''
            if win:
                # The header is the only change needed to check the
                # same strategy under the unrestricted rules.
                head,body=graph.split(b'\n',1)
                ordinary = head.rsplit(b' ',1)[0].replace(b'QP11',b'QP6')+b'\n'+body
                unbound = call([folder/'verify'],ordinary)
                if not unbound.startswith(b'ACCEPT ') or b' WIN ' not in unbound:
                    raise ValueError(f'invalid unrestricted transfer for {game}')
                previous = Path('certificates',f'{side}-{side}-{count}-{plies-2}.live.qb.zst')
                low = read(previous)
                if b' NO_WIN_WITHIN_BOUND ' not in call([folder/'verify'],low):
                    raise ValueError(f'invalid earlier bound for {game}')
                output = call([folder/'variation'],low+graph)
                values = parse(output.decode())
                if values[:4]!=(side,side,(count,count,0,lead),winner) or len(values[4])!=plies:
                    raise ValueError(f'wrong variation for {game}')
                replay(*values)
                line = Path('lead-lines',game+'.moves')
                if args.save: line.write_bytes(output)
                if line.read_bytes()!=output:
                    raise ValueError(f'line changed for {game}')
            records.append([side,count,winner,plies,lead,level,kind,int(receipt[len(expected):]),proof,sha256(graph).hexdigest(),line])
    if args.csv:
        with args.csv.open('w') as stream:
            out=csv.writer(stream,lineterminator='\n')
            out.writerow('side stock_each target optimal_plies minimum_lead tested_lead claim records proof sha256 line'.split())
            out.writerows(records)
    print(f'{len(list(games()))} minimal wall leads, {len(records)} claims checked.')


if __name__=='__main__':
    main()
