#!/usr/bin/env python3
"""Certify a two-step threat on a 7 by 7 board via a change of wall order."""
from argparse import ArgumentParser
from collections import Counter
import csv
from pathlib import Path
from seven_order import ADJ,CELLS,CUT,WALLS,blocked,edge,play,check,audit
from doublewalls import validate
from replay import replay

# Each listed square has a legal history from the ordinary starting position.
PRE={
    'a2':'c1 d6 b1 d5 a1 d4 a2 d3',
    'b1':'c1 d6 b1 d5 a1 d4 b1 d3',
    'b3':'c1 d6 b1 d5 b2 d4 b3 d3',
    'c2':'c1 d6 b1 d5 b2 d4 c2 d3',
    'd1':'c1 d6 b1 d5 c1 d4 d1 d3',
    'c4':'c1 d6 c2 d5 c3 d4 c4 d3',
}
BAR={'c1h','d1h'}
START={'c2h','d2h'}


def goal(state):
    check(state.who==1 and state.pawns[1]=='d2')
    barriers=blocked(state.walls)
    if edge(CELLS['d2'],CELLS['d1']) in barriers:return ''
    if state.pawns[0]!='d1':return 'd1'
    for m in ['c1','e1']:
        if edge(CELLS['d1'],CELLS[m]) not in barriers:return m
    return ''


def swaps(start,verify):
    seq=tuple(PRE[start].split())
    s=play(seq)
    check(s.pawns==(start,'d3') and not s.walls and s.stock==(5,5) and not s.who)
    replay(7,7,5,2,seq,complete=False)
    if verify:audit(s,seq)
    # From rank four or lower P1 cannot reach rank seven in the single
    # pawn turn that follows a first wall, even by jumping.
    check(int(start[1])<=4)
    critical=BAR|START
    if start=='d1':critical|={'c1v','d1v'}
    results={}
    for i in sorted(WALLS.keys()-critical):
        pos=s.apply(i).apply('d2')
        line=(*seq,i,'d2')
        check(pos is not None)
        if verify:audit(pos,line)
        for j,q in pos.legal():
            answer=goal(q)
            if answer:
                if verify:replay(7,7,5,2,[*line,j,answer])
                results[i,j]=answer
                continue
            check(j in BAR,(line,j,q))
            reverse=(*seq,j,'d2',i)
            check(play(reverse)==q,(line,j,reverse))
            if verify:
                replay(7,7,5,2,[*line,j],complete=False)
                replay(7,7,5,2,reverse,complete=False)
            results[i,j]='swap'
    return seq,critical,results


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('pawns',nargs='*')
    parser.add_argument('--audit',action='store_true')
    parser.add_argument('--verify',type=Path,default=Path('build/verify'))
    parser.add_argument('--folder',type=Path,default=Path('certificates/first-60'))
    parser.add_argument('--structural',action='store_true',help='check only the reduction to four or six cases')
    parser.add_argument('--csv',type=Path)
    opt=parser.parse_args()
    rows=[]
    missing=0
    for p in (opt.pawns or PRE):
        seq,critical,out=swaps(p,opt.audit)
        n=Counter(out.values())
        print(p,'direct checks needed',len(critical),'covered if successful',72-len(critical),
              'next moves',len(out),'immediate wins',len(out)-n['swap'],'exchanges',n['swap'],flush=True)
        for (i,j),r in out.items():rows.append([p,i,'d2',j,r])
        if opt.structural:continue
        verified={}
        for file in sorted(opt.folder.glob(f'first-*-*-{p}.qb.zst'),reverse=True):
            if verified.keys()>=critical:break
            proof,count=validate(file,opt.verify,60,free_path=True)
            for i,(state,path,reply,ref) in proof.items():
                if path[:-1]!=seq or i not in critical:continue
                if i in BAR and reply!='d2':continue
                check(state==play((*seq,i)))
                if i not in verified:
                    verified[i]=(reply,ref,file.name)
        print('Checked',p,sorted(verified.items()),flush=True)
        if verified.keys()>=critical:
            print('P2 wins by ply 60 against all 72 first walls at',p)
        else:
            missing+=len(critical-verified.keys())
            print('Missing',p,sorted(critical-verified.keys()))
    if opt.csv:
        with opt.csv.open('w',newline='') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['P1_square','P1_first_wall','P2_step','P1_move','P2_goal_or_exchange'])
            w.writerows(rows)
    if missing:raise SystemExit(3)

if __name__=='__main__':main()
