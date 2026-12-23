#!/usr/bin/env python3
"""Measure four deadline defenses in two drawn positions, with and without repetition cuts."""
from pathlib import Path
import tempfile,resource,subprocess as sp,argparse,re
from draw7 import LINES,encode,check

def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime+r.ru_stime

def trial(opt,cycle,who,line,hints,used):
    engine=opt.folder/('cyclic' if cycle else 'streamwide')
    args=[engine,'7','7','5',str(who),'36','36']
    args+='--bits 19 --slots 40 --order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --fence 13'.split()
    if cycle:args+=['--loop']
    args+=['--hints',hints]
    if used:args+=['--keep-hints',used]
    args+=['--limit','7200000','--proof','-','--line',*line]
    t=cpu()
    with tempfile.TemporaryFile() as logs:
        with sp.Popen(args,stdout=sp.PIPE,stderr=logs) as solver:
            r=sp.run([opt.verify],stdin=solver.stdout,capture_output=True)
            solver.stdout.close()
            rc=solver.wait()
        elapsed=cpu()-t
        logs.seek(0)
        data=logs.read().decode()
    check(rc==r.returncode==0,r.stderr[-200:],data[-250:])
    encoded=','.join(str(encode(m,who)) for m in line)
    m=re.fullmatch(f'ACCEPT_BRANCH 7x7 stock=5 target=P{who} turns_left=36 NO_WIN_WITHIN_BOUND records=([0-9]+) line={encoded}\n',r.stdout.decode())
    check(m,r.stdout,r.stderr)
    n=int(re.search(r'^plies=\d+ refuted .*? nodes=(\d+)',data,re.M)[1])
    if cycle:check(b' left=0 ' in r.stderr)
    print('cycle' if cycle else 'ordinary',who,*line,'visits',n,'records',m[1],'CPU incl checker',round(elapsed,3),flush=True)
    return n,int(m[1]),elapsed

def run(opt):
    total=[]
    with tempfile.TemporaryDirectory() as temp:
        for cyclic in [False,True]:
            out=[]
            for who in [1,2]:
                for tag,history in LINES.items():
                    dest=opt.hints/f'cycle-{tag}-{who}.hints'
                    inputfile=opt.make[who-1] if opt.make else dest
                    used=Path(temp)/f'{cyclic}-{tag}-{who}' if opt.make else None
                    out.append(trial(opt,cyclic,who,history,inputfile,used))
                    if cyclic and opt.make:
                        prior=Path(temp)/f'False-{tag}-{who}'
                        dest.write_bytes(b''.join(sorted(set(prior.read_bytes().splitlines(True))|set(used.read_bytes().splitlines(True)))))
            total.append([sum(k) for k in zip(*out)])
        for sums,flag in zip(total,['ordinary','cycle']):
            print('total',flag,'visits',sums[0],'records',sums[1],'CPU incl checker',round(sums[2],3))
        print('Visit reduction %.2f%%, record reduction %.2f%%, CPU reduction %.2f%%.'%tuple(100*(1-b/a) for a,b in zip(*total)))
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--make',type=Path,nargs=2)
    a.add_argument('--hints',type=Path,default=Path('hints'))
    a.add_argument('--folder',type=Path,default=Path('build'))
    a.add_argument('--verify',type=Path,default=Path('build/verify'))
    run(a.parse_args())
