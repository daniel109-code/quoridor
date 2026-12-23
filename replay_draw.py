#!/usr/bin/env python3
"""Check both sides of a seven-ply draw without storing the large proof stream."""
import hashlib, re, subprocess as sp, argparse, tempfile
from pathlib import Path
from draw7 import check,BASE,SIDE,encode,MORE
from replay import replay

def regenerate(history,who,engine,checker,limit,small=False,*,alternate=None):
    key=(f'7-7-5-draw.{history[4]}-{who}' if small else f'7-7-5-noloss.{history[4]}-{who}')
    if alternate:
        check(alternate in MORE and MORE[alternate]==history and not small)
        key=f'7-7-5-noloss.{alternate}-{who}'
    replay(7,7,5,1,history,complete=False)
    sha=Path('results',f'proof-{key}.raw.sha256').read_text().split()[0]
    cmd=[engine,'7','7','5',str(who),'85','85','--bits','19' if small or alternate else '20','--slots','40' if small else '48']
    cmd+='--order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --fence 13 --loop'.split()
    cmd+=['--hints',Path('hints',key+'.hints'),'--limit',str(limit),'--proof','-','--line',*history]
    h=hashlib.sha256()
    with tempfile.TemporaryFile() as logs,sp.Popen(cmd,stdout=sp.PIPE,stderr=logs) as s,sp.Popen([checker],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE) as v:
        for chunk in iter(lambda:s.stdout.read(1024*1024),b''):
            h.update(chunk)
            v.stdin.write(chunk)
        v.stdin.close()
        s.stdout.close()
        check(s.wait()==0 and v.wait()==0,key)
        result=v.stdout.read().decode()
        summary=v.stderr.read()
    check(h.hexdigest()==sha,key,'proof digest changed',h.hexdigest(),sha)
    codes=','.join(str(encode(m,who)) for m in history)
    m=re.fullmatch(f'ACCEPT_DEFENSE 7x7 stock=5 target=P{who} NEVER_FORCED records=([0-9]+) line={codes}\n',result)
    check(m and b'left=0 finite=0' in summary,result,summary[-250:])
    print(key,'checked',m[1],'records. SHA256',sha,flush=True)
    return int(m[1])

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--engine',type=Path,default=Path('build/forever'))
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--wall',choices=('a3v','c1v'),default='a3v')
    arg.add_argument('--extra',action='store_true',help='check the two additional a3v nine-ply streams')
    arg.add_argument('--more',action='store_true',help='check additional pairs of drawing strategies')
    opt=arg.parse_args()
    if opt.more:
        check(not opt.extra)
        for tag,line in MORE.items():
            n=sum(regenerate(line,target,opt.engine,opt.verify,22850000,alternate=tag) for target in [1,2])
            print('DRAW',' '.join(line),n,'checked records')
        return
    line=SIDE if opt.wall=='a3v' else BASE
    if opt.extra:
        check(opt.wall=='a3v')
        line=line+['d5h','d3h']
    n=0
    for target in [1,2]:
        n+=regenerate(line,target,opt.engine,opt.verify,27500000 if opt.extra else 255000000,opt.extra)
    print('DRAW',' '.join(line),n,'checked records')
if __name__=='__main__':main()
