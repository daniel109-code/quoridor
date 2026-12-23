"""Resume completed local checks of full even-length opening branches.

Only for a locally trusted replay log from check_streams.py. A fresh check
is the default in all proof programs. These logs alone are not evidence.
"""
from pathlib import Path
import hashlib,json,re
from seven_order import check
from branches import inventory

def entries(names):
    for name in names:
        if not name.startswith('7-7-5-'):continue
        row,=[e for e in inventory if e.key==name]
        n,k,p,t,d=row.request()
        check((n,k,p)==(7,5,2) and row.win and row.line and not row.reply)
        check(not row.prior and len(row.line.split())%2==0 and t<=60)
        yield row

def snapshot(names):
    data={}
    for e in entries(names):
        receipt=Path('results',f'verify-{e.key}.log').read_text().strip()
        n=e.row()[9]
        check(re.fullmatch(e.expected(),receipt) and int(n)>0)
        data[e.key]=dict(line=e.line,options=e.options,verdict=receipt,
                         sha256=e.digest(),
                         hints=hashlib.sha256(Path('hints',e.key+'.hints').read_bytes()).hexdigest())
    check(data)
    return data

def local(names,record,lines):
    check(set(record)<=set(names) and snapshot(record)==record,'changed branch inputs')
    event=[s for s in lines if s.startswith(('ACCEPT_BRANCH ','7-7-5-','All streams verified.'))]
    expected=[];total=0
    for e in entries(record):
        n=int(e.row()[9])
        total+=n
        expected.extend([record[e.key]['verdict'],f'{e.key} {n} claims, P2 plays {e.line.split()[-1]}'])
    expected.append(f'All streams verified. {len(record)} files, {total} claims.')
    check(event==expected and lines[-1:]==expected[-1:])
    return set(record)

def recover(names,log,fingerprint):
    prior=local(names,json.loads(fingerprint.read_text()),log.read_text().splitlines())
    print('Local replay',log,len(prior),'matched complete branches',flush=True)
    return prior

if __name__=='__main__':
    import argparse
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('manifest',type=Path)
    a.add_argument('stamp',type=Path)
    a.add_argument('--check',type=Path)
    opt=a.parse_args()
    names=opt.manifest.read_text().splitlines()
    if opt.check:
        recover(names,opt.check,opt.stamp)
    else:
        with opt.stamp.open('x') as out:json.dump(snapshot(names),out,indent=2)
