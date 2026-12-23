#!/usr/bin/env python3
"""Check multiple first-wall positions when reading each 7x7 proof stream."""
import argparse, csv, hashlib, re, subprocess as sp
from pathlib import Path
from shlex import join
from time import ctime
from pawnfront import tree, obligations
from seven import decode,check
from seven_order import play, WALLS
from seven_progress import reflected
from replay import replay

def targets(deadline=60):
    # A query is anchored at a legal representative of a particular state.
    # Include both orientations so the verifier need not guess a reflection.
    roots=obligations(tree()[0])[0]
    table={}
    for key,paths in sorted(roots.items()):
        for moves in (paths[0],tuple(map(reflected,paths[0]))):
            table.setdefault((len(moves),play(moves)),moves)
    return list(table.values())

def requests(file,keys,deadline=60,*,sign=1,stock=5):
    check(sign in (-1,1) and type(stock) is int and 0<=stock<=10)
    player=2-deadline%2
    code={decode(i,player):i for i in [*range(36),*range(64,100),*range(128,177)]}
    with file.open('w') as f:
        print('QL1 7 7',stock,player,sign,len(keys),file=f)
        for x in keys:
            left=(deadline+1)//2-(len(x)+2-player)//2
            check(0<left<=120)
            print(left,len(x),*(code[m] for m in x),file=f)

def read_transcript(path,keys,deadline=60,complete=False,*,sign=1,stock=5):
    check(sign in (-1,1) and type(stock) is int and 0<=stock<=10)
    lines=path.read_text().split('\n')[:-1]
    check(lines or not complete)
    if not lines:return
    player=2-deadline%2
    check(lines[0]==f'REQUESTS 7x7 stock={stock} target=P{player} sign={sign} total={len(keys)}')
    seen=set()
    last=0
    for s in lines[1:]:
        if s.startswith('MATCHED'):
            check(s==f'MATCHED {len(seen)}/{len(keys)}' and s==lines[-1])
            return
        m=re.fullmatch(r'FOUND (\d+) records=(\d+) bound=(-?\d+) reply=(-?\d+)',s)
        check(m,s)
        j,idx,t,reply=map(int,m.groups())
        check(j not in seen and j<len(keys) and idx>0 and idx>=last)
        seen.add(j)
        last=idx
        line=keys[j]
        used=(len(line)+2-player)//2
        check(sign*t>0 and t<=sign*((deadline+1)//2-used))
        r=decode(reply,player) if reply>=0 else ''
        side=player if sign>0 else 3-player
        if r:replay(7,7,stock,side,[*line,r],complete=len(r)==2 and r[1]==('1' if side==2 else '7'))
        yield line,r,path,idx,2*(abs(t)+used)-(2-player)
    check(not complete,'unfinished lookup')

def run(opt,idx,row,keys):
    path=row['prefix'].split()
    moves=row['P1_next'].split()
    q=opt.query
    d=30-len(path)//2
    key=f'7-7-5-60.map-{opt.round:02}-{idx:02}'
    base=Path('scratch',key)
    log=Path('results',f'stream-{key}.log')
    cover=Path('results',f'map-{key}.log')
    receipt=Path('results',f'verify-{key}.log')
    digest=Path('results',f'proof-{key}.raw.sha256')
    proof=opt.tools/'streamwide'
    checker=opt.tools/'verify'
    check(not log.exists() and not cover.exists(),key)
    print('BEGIN',key,*path,len(moves),ctime(),flush=True)
    cmd=[proof,'7','7','5','2',d,d,'--bits',opt.bits,'--slots',opt.slots]
    cmd+='--order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --positive --loop --escape 25000 --batch'.split()
    cmd+=['--warm',opt.warm]
    if opt.hints:cmd+=['--hints',opt.hints]
    for m in moves:cmd+=['--member',m]
    cmd+=['--limit',opt.limit,'--stats','--write-hints',str(base)+'.hints','--hint-cost',700,'--proof','-']
    if path:cmd+=['--line',*path]
    cmd=list(map(str,cmd))
    Path(str(base)+'.cmd').write_text(join(cmd)+'\n')
    with log.open('wb') as stream,cover.open('wb') as notices,receipt.open('wb') as verdict,digest.open('wb') as signature:
        solver=sp.Popen(cmd,stdout=sp.PIPE,stderr=stream)
        # tee duplicates an ordinary binary stream for SHA-256 and the checker.
        sha=sp.Popen(['sha256sum'],stdin=sp.PIPE,stdout=signature)
        dup=sp.Popen(['tee','/dev/fd/'+str(sha.stdin.fileno())],stdin=solver.stdout,stdout=sp.PIPE,pass_fds=(sha.stdin.fileno(),))
        sha.stdin.close()
        solver.stdout.close()
        verify=sp.Popen([checker,'--lookup',q],stdin=dup.stdout,stdout=verdict,stderr=notices)
        dup.stdout.close()
        codes=(verify.wait(),dup.wait(),solver.wait(),sha.wait())
    check(codes==(3,0,3,0),codes)
    check(re.fullmatch(r'INCOMPLETE records=\d+\n',receipt.read_text()))
    hits=list(read_transcript(cover,keys,complete=True))
    relevant={play([*path,m]).normal() for m in moves}
    saved={play(line).normal() for line,*_ in hits}
    print('END',key,'wanted',len(relevant),'proved',len(relevant&saved),'all matches',len(saved),'missing',
          *(m for m in moves if play([*path,m]).normal() not in saved),ctime(),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--query',type=Path,required=True)
    p.add_argument('--queue',type=Path)
    p.add_argument('--hints',type=Path)
    p.add_argument('--tools',type=Path,default=Path('build'))
    p.add_argument('--round',type=int,default=1)
    p.add_argument('--first',type=int,default=0)
    p.add_argument('--last',type=int)
    p.add_argument('--warm',type=int,default=12)
    p.add_argument('--limit',type=int,default=2000000)
    p.add_argument('--bits',type=int,default=19)
    p.add_argument('--slots',type=int,default=40)
    opt=p.parse_args()
    keys=targets()
    requests(opt.query,keys)
    print('REQUESTS',len(keys),hashlib.sha256(opt.query.read_bytes()).hexdigest())
    if not opt.queue:return
    with opt.queue.open() as f:
        rows=[r for r in csv.DictReader(f) if r['P1_walls']=='1' and r['target_ply']=='60']
    for i,r in list(enumerate(rows))[opt.first:opt.last]:
        run(opt,i,r,keys)

if __name__=='__main__':main()
