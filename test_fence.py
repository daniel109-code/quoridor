#!/usr/bin/env python3
"""Run the same six 7x7 subgames with automatic and manual wall protection."""
import argparse, re, hashlib, subprocess as sp
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import deque
from seven_order import play,check,CELLS,ADJ,edge,blocked
from first_reuse import requests,read_transcript
from replay import replay

def positions():
    return [tuple((prefix+' e3 c5v').split()) for prefix in [
        'e1 d6 e2 d5 d2 d4 d2h d3 c3v',
        'c1 d6 b1 d5 b2 d4 c3v d3 d2h',
        'e1 d6 f1 d5 f2 d4 d2h d3 c3v',
        'c1 d6 b1 d5 c1 d4 c3v d3 d2h',
        'e1 d6 f1 d5 e1 d4 d2h d3 c3v',
        'c1 d6 b1 d5 a1 d4 c3v d3 d2h']]

def distance(s):
    cuts=blocked(s.walls)
    start=CELLS[s.pawns[1]]
    seen={start}
    q=deque([(start,0)])
    while q:
        pos,d=q.popleft()
        if pos[1]==0:return d
        for z in ADJ[pos]:
            if z not in seen and edge(pos,z) not in cuts:
                q.append((z,d+1));seen.add(z)
    raise ValueError('disconnected')

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--full',action='store_true')
    opt=arg.parse_args()
    keys=positions()
    base='7 7 5 2 30 30 --bits 17 --slots 16 --order --forward-hints --local --shift --sibling --trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 --colors 7 --rebut 15 --refuge 15 --fuse 3 --similar 3 --positive --loop --escape 25000 --scatter --limit 1250000 --proof -'.split()
    with TemporaryDirectory() as work:
        tmp=Path(work)
        path=tmp/'cases'
        requests(path,keys)
        manual=tmp/'suggestions'
        with manual.open('w') as f:
            for t in keys:
                s=play(t)
                check(s.who==1 and s.pawns[1]=='e3' and s.stock==(2,5))
                p=CELLS[s.pawns[0]]
                result=distance(s),distance(s.apply('f2h')),distance(s.apply('f2v'))
                check(result==(3,12,3),result)
                check(not s.apply('f2v').apply('f2h'))
                replay(7,7,5,2,[*t,'f2v'],complete=False)
                # P2 is normalized toward the seventh row in QP7.
                print('8000000 100100',33+((p[0]+7*(6-p[1]))<<7)+(5<<14)+(2<<19)+(1<<24),93,file=f)
        print('P2 distance from e3 before either wall, with f2h and with f2v',result)
        expected=None
        for tag in (['baseline'] if opt.full else [])+['manual','automatic','replay']:
            opts={'manual':['--hints',manual],'baseline':[],'automatic':['--fence','13'],
                  'replay':['--fence','13','--hints','hints/fence.hints']}[tag]
            solver=sp.Popen([opt.engine,*base,'--positions',path,*opts],stdout=sp.PIPE,stderr=sp.PIPE)
            digest=hashlib.sha256()
            report=tmp/'answers'
            with report.open('wb') as messages:
                judge=sp.Popen([opt.verify,'--lookup',path],stdin=sp.PIPE,stdout=sp.PIPE,stderr=messages)
                for data in iter(lambda:solver.stdout.read(1<<18),b''):
                    judge.stdin.write(data)
                    digest.update(data)
                judge.stdin.close()
                verdict=judge.stdout.read().decode().strip()
            log=solver.stderr.read().decode()
            check(solver.wait()==3 and judge.wait()==3,log[-220:],report.read_text()[-220:])
            matches=list(read_transcript(report,keys,complete=True))
            check(re.fullmatch('INCOMPLETE records=[0-9]+',verdict))
            cost=int(re.search(r'^POSITIONS \d+/6 solved in (\d+)',log,re.M)[1])
            if tag=='baseline':
                check(not matches and cost==7500000)
            elif tag=='replay':
                check(len(matches)==6 and all(m=='f2v' for _,m,*_ in matches))
                check(cost==553160 and verdict=='INCOMPLETE records=75966')
                check(digest.hexdigest()=='89779ce32546f0d552553affd992266154bcd98be91827ee2dc0ce4f67e9a1a2')
            else:
                check(len(matches)==5 and all(m=='f2v' for _,m,*_ in matches))
                check({t for t,m,*_ in matches}==set(keys)-{keys[2]})
                check(cost==1869621)
                if expected:check(digest.digest()==expected)
                else:expected=digest.digest()
            print(tag,'checked',len(matches),'of 6 in',cost,'visits',digest.hexdigest(),flush=True)
        for option,value in [('fence','128'),('fence-lift','0'),('fence-stock','0'),('fence-dist','-1'),('fence-lead','32')]:
            proc=sp.run([opt.engine,*base,'--positions',path,'--'+option,value],capture_output=True)
            check(proc.returncode==2 and not proc.stdout)
        print('Identical manual and automatic streams. Five invalid configurations rejected.')
if __name__=='__main__':main()
