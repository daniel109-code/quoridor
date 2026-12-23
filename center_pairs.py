#!/usr/bin/env python3
"""Verify the response to two consecutive walls after d2 d6 d3 d5."""
from pathlib import Path
import csv,argparse,re,subprocess as sp
from branches import inventory
from three_plan import Facts,Plan
from doublewalls import histories,scan,rows,check,play
from extensions import request_lines
from seven_progress import reflected
from replay import replay

def read_base(table,side,verify,draft):
    if draft:
        path=Path('scratch/v375-'+('side' if side else 'center')+'-proof.csv')
        print('DRAFT. Treating earlier checks as assumptions for scheduling.')
        return list(csv.reader(path.open()))[1:],0
    solved,count=scan(Path('certificates/pairs-54'),verify,54,table,False)
    return list(rows(54,table,solved)),count

def solve(opt):
    table=histories(54,left=opt.side)
    out,total=read_base(table,opt.side,opt.verify,opt.draft)
    checked={tuple(row[1].split()) for row in out}
    count=sum(map(len,table.values()))
    check(count==4920 and all(len(line)==7 for line in checked))
    direct=sum(len(paths) for paths in table.values() if all(line in checked for line in paths))
    check(direct==len(checked)==len(out))
    print('Base claims',total,'cover',direct,'of',count,'histories by ply 54.')
    facts=Facts()
    if not opt.side and opt.ply==60:
        entry,=[b for b in inventory if b.key=='7-7-5-60.right']
        path=tuple(entry.line.split())
        check(entry.win and entry.request()==(7,5,2,60,26) and len(path)==8)
        if opt.draft:
            row=entry.row()
            source=row[10];n=int(row[9])
        else:
            source=Path('certificates/7-7-5-60.right.live.qb.zst')
            with sp.Popen(['zstd','-qdc',source],stdout=sp.PIPE) as unzip:
                status=sp.run([opt.verify],stdin=unzip.stdout,stdout=sp.PIPE,check=True)
                unzip.stdout.close()
                check(unzip.wait()==0)
            verified=re.fullmatch(entry.expected(),status.stdout.decode().strip())
            check(verified,source)
            n=int(verified[1])
        facts.register(path[:-1],path[-1],str(source),n,60)
        facts.amount+=n
    elif opt.side:
        for target in [54,60]:
            if target>opt.ply:continue
            facts.load(Path(f'certificates/mid-{target}'),opt.verify,target=target,draft=opt.draft)
    if opt.choices:
        moves=[line for file in opt.choices for line in request_lines(file)]
    else:
        moves=[tuple(f'd2 d6 d3 d5 c3v c5 {j} c4'.split()) for j in ('a2h','c2h')]
    plan=Plan(facts,moves,0,True,opt.ply)
    for k,paths in table.items():
        ref=paths[0]
        if ref in checked:continue
        s=play(ref)
        ok=plan.verify(ref,s)
        print('Extension',' '.join(ref),'OK' if ok else 'open')
        if not ok:continue
        data=next(row for row in plan.rows if row[0]==' '.join(ref))
        act=data[1]
        for line in paths:
            check(play(line).normal()==k)
            mirror=play(line)!=s
            reply=reflected(act) if mirror else act
            if reply:replay(7,7,5,2,[*line,reply],complete=False)
            out.append([opt.ply,' '.join(line),reply,data[3] or 'extension',data[4],data[0],int(mirror),act,0])
    plan.save(opt.detail,opt.queue)
    n=len(out)
    print('Additional checked claims',facts.amount,'P1 replies examined',plan.edges,'unresolved leaves',len(plan.unsolved))
    print('Proved',n,'of',count,'histories. Distinct states after two walls',len(table))
    if opt.csv:
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('target_ply moves P2_response proof_file record checked_history reflected original_reply join_after_reply'.split())
            w.writerows(sorted(out,key=lambda r:r[1]))
    if opt.draft or n!=count:raise SystemExit(3)
    check(not plan.unsolved and {tuple(row[1].split()) for row in out}=={line for paths in table.values() for line in paths})
    print('Verified. With five walls each after d2 d6 d3 d5, if P1 plays walls on turns five and seven, P2 can force a win by turn',opt.ply)

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--choices',nargs='+',type=Path)
    arg.add_argument('--ply',type=int,choices=(54,60),default=60)
    arg.add_argument('--side',action='store_true',help='answer c3v and d3v with sideways moves')
    arg.add_argument('--draft',action='store_true',help='read cached data for scheduling only')
    for s in ('csv','detail','queue'):arg.add_argument('--'+s,type=Path)
    solve(arg.parse_args())
