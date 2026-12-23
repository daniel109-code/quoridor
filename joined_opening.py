#!/usr/bin/env python3
"""Replay and check two overlapping opening strategies on 7x7 with five walls.

Default mode asks for the underlying proofs, streams them into verify, and
only then composes the answers. A local continuation is also available for
interruptible work. It trusts the earlier local checker output, just as
resuming from a saved exhaustive table trusts the table. Don't take logs
from an untrusted source or treat local continuation records as proofs.
"""
import argparse, csv, hashlib, json
from pathlib import Path
from types import SimpleNamespace
from seven_order import check
from side_plan import Evidence
from double_plan import Double
from extensions import request_lines
from opening_plan import foundations,check_moves


def digest(root):
    h=hashlib.sha256()
    for name in ['recipe.json','games.lines','matches.log','thin.hints.zst']:
        b=(root/name).read_bytes()
        h.update(len(b).to_bytes(8,'big'));h.update(b)
    return h.hexdigest()


def read_names(path):
    names=path.read_text().splitlines()
    check(names and all(names) and len(names)==len(set(names)))
    return names


def confirmation(path):
    p=json.loads((path/'recipe.json').read_text())
    n=sum(1 for _ in request_lines(path/'games.lines'))
    return (f'{path} replay {n} games',
            f"{p['result']} confirmed {p['answers']} claims {p['records']} SHA256 {p['sha256']}",
            'Matched the original proof digest and all query results.',
            f"Recipe {path} {p['records']} claims {p['answers']} positions")


def read_local(path,checkpoint):
    """Match each observed replay against all current files. Fail closed."""
    lines=path.read_text().splitlines()
    check(lines and (lines[-1].startswith('All streams verified.') or
                     lines[-1].startswith('ACCEPT P2 can force a win by ply 60 against the ')),path)
    checked=set()
    for i,line in enumerate(lines):
        if not line.startswith('Recipe '): continue
        label=line.split()[1]
        folder=Path(label)
        check(label in checkpoint and digest(folder)==checkpoint[label],label,'changed files')
        check(label not in checked and i>=3 and tuple(lines[i-3:i+1])==confirmation(folder),
              path,label,'missing or changed checker transcript')
        checked.add(label)
    check(checked,path)
    print('Local replay',path,len(checked),'matched recipes',flush=True)
    return checked


def additional(facts,names,opt):
    previous=set()
    branches=set()
    if getattr(opt,'local_branches',None):
        from local_branches import recover
        check(opt.checked and not opt.draft,'local branch results require local continuation')
        branches=recover(names,*opt.local_branches)
    if opt.checked:
        check(opt.checkpoint is not None)
        cp=json.loads(opt.checkpoint.read_text())
        for path in opt.checked:
            group=read_local(path,cp)
            check(not previous.intersection(group),'duplicates',path)
            previous.update(group)
        check(previous<=set(names),'unlisted prior recipes')
    fresh=0
    for name in names:
        if name.startswith('7-7-5-'):
            facts.branch(name,opt.verify,draft=name in branches)
        else:
            check(name.startswith('recipes/'))
            facts.recipes([Path(name)],opt.engine,opt.verify,draft=name in previous)
            fresh+=int(name not in previous)
    print('Recipe replays here',fresh,'in preceding runs',len(previous),flush=True)
    facts.index()


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--verify',type=Path,default=Path('build/verify'))
    a.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    a.add_argument('--deadline',type=int,default=60)
    a.add_argument('--stem',default='opening64')
    a.add_argument('--checked',nargs='+',type=Path,help='trusted local transcripts, never needed for a fresh check')
    a.add_argument('--checkpoint',type=Path)
    a.add_argument('--snapshot',type=Path,help='fingerprint all recipe files and exit without checking')
    a.add_argument('--output',type=Path,default=Path('.'))
    opt=a.parse_args()
    names=read_names(Path(opt.stem+'.manifest'))
    check(set(read_names(Path('double.manifest')))<=set(names))
    if opt.snapshot:
        with opt.snapshot.open('x') as out:
            json.dump({n:digest(Path(n)) for n in names if n.startswith('recipes/')},out,sort_keys=True,indent=2)
        return
    if opt.checked:print('LOCAL CONTINUATION. Assumes the listed independent replay runs.',flush=True)
    facts=Evidence()
    # The compressed proofs and both small side tables are always checked.
    foundations(facts,opt.verify,False)
    additional(facts,names,opt)
    plan=Double(facts,list(request_lines(Path('double-choices.lines'))),5,True)
    check(plan.assess())
    plan.save(opt.output/'double-evidence.csv',opt.output/'double.needs')
    with (opt.output/'double7.csv').open('w') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['first_wall','P2','second_wall','status','representative','reflected'])
        writer.writerows(sorted(plan.summary))
    print('Double-wall strategy covers all 4920 early wall sequences.',flush=True)
    opt.draft=False
    opt.choices=[Path(opt.stem+'.lines')]
    opt.moves=Path(opt.stem+'.moves')
    opt.csv=opt.output/(opt.stem+'-evidence.csv')
    opt.queue=opt.output/(opt.stem+'.needs')
    opt.summary=opt.output/(opt.stem+'.csv')
    opt.local=bool(opt.checked)
    check_moves(facts,opt)
    if opt.checked:print('Local continuation complete. Omit --checked and --checkpoint for a fresh proof.')
    else:print('Both strategies verified from the underlying proofs.')
if __name__=='__main__':main()
