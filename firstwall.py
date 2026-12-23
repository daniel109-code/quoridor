#!/usr/bin/env python3
"""Check the winner after every move from any position without walls."""
import csv
from argparse import ArgumentParser
from pathlib import Path
from validate import solve

def label(cell):
    return chr(97+cell[0])+str(cell[1]+1)

def destinations(grid,p,q):
    out=grid[p]-{q}
    if q in grid[p]:
        landing=(2*q[0]-p[0],2*q[1]-p[1])
        out |= {landing} if landing in grid[q] else grid[q]-{p}
    return out

def load(path):
    header,data=path.read_bytes().split(b'\n',1)
    tag,*values=header.split()
    w,h,k=map(int,values)
    assert tag==b'OP1' and w>=3 and h>=3 and k>=1
    n=w*h
    pairs={(x,y):i for i,(x,y) in enumerate((x,y) for x in range(n-w)
                                             for y in range(w,n) if x!=y)}
    walls=[label((i,j))+o for o in 'hv' for j in range(h-1) for i in range(w-1)]
    offset={name:i*len(pairs) for i,name in enumerate(walls+[''])}
    assert len(data)==len(offset)*len(pairs)
    def slot(p):return p[0]+w*p[1]
    def reverse(p):return p[0]+w*(h-1-p[1])
    def winner(p,q,wall,p1turn,spent_by_first=False):
        # With one wall spent the lower-stock player's index is zero.
        # With equal stocks on the empty board both indices are zero.
        mirror=wall[0]+str(h-int(wall[1:-1]))+wall[-1] if wall else ''
        u=data[offset[wall]+pairs[slot(p),slot(q)]]
        v=data[offset[mirror]+pairs[reverse(q),reverse(p)]]
        first=(u//16 if p1turn else u%16)<=int(bool(wall) and not spent_by_first)
        second=(v%16 if p1turn else v//16)<=int(bool(wall) and spent_by_first)
        assert not(first and second)
        return 'P1' if first else 'P2' if second else 'D'
    *_,layout=solve(w,h,0,0)
    all_walls,grid,_=layout(frozenset())
    assert set(all_walls)==set(walls)

    def options(p,q,turn,wall='',by1=False):
        stand=winner(p,q,wall,turn,by1)
        out={}
        graph=layout(frozenset((wall,)))[1] if wall else grid
        for m in sorted(destinations(graph,p,q) if turn else destinations(graph,q,p)):
            if (m[1]==h-1 if turn else m[1]==0):
                win='P1' if turn else 'P2'
            else:win=winner(m,q,wall,False,by1) if turn else winner(p,m,wall,True,by1)
            out[label(m)]=win
        if not wall:
            for choice in walls:
                out[choice]=winner(p,q,choice,not turn,turn)
        return stand,out
    return options, w,h,k,grid,walls
def cell(s):
    return ord(s[0])-97,int(s[1:])-1


def adjacency(path):
    options,w,h,k,grid,walls=load(path)
    states={}
    for p in grid:
        for q in grid:
            if p==q or p[1]==h-1 or q[1]==0:
                continue
            for turn in (True,False):
                stand,moves=options(p,q,turn)
                assert stand in ('P1','P2','D')
                nexts={}
                for name,win in moves.items():
                    dest=cell(name) if name[-1] not in 'hv' else None
                    if dest is not None and dest[1]!=(h-1 if turn else 0):
                        child=(dest,q,False) if turn else (p,dest,True)
                    else:
                        child=win
                    nexts[name]=child
                states[p,q,turn]=(stand,moves,nexts)
    for stand,moves,edges in states.values():
        for m,child in edges.items():
            assert moves[m]==(child if isinstance(child,str) else states[child][0])
    return ((w,h,k),((w//2,0),(w//2,h-1),True),states)


def solve_phase(states,restrict=None,forward=False):
    """Treat the first wall as an exit carrying its unrestricted outcome.

    A restricted player has only pawn moves until the first wall.
    If forward is true, require strictly increasing rank progress.
    """
    wins={'P1':'P1','P2':'P2','D':'D'}
    depth={'P1':0,'P2':0}
    graph={}
    for state,(_,_,edges) in states.items():
        p,q,turn=state
        me='P1' if turn else 'P2'
        def permitted(name):
            if restrict!=me:
                return True
            if name[-1] in 'hv':
                return False
            if not forward:
                return True
            z=cell(name)
            return z[1]>p[1] if turn else z[1]<q[1]
        graph[state]=[(name,ch) for name,ch in edges.items() if permitted(name)]
        if not graph[state]:
            # No strictly forward choice, so this policy cannot guarantee a win.
            assert forward and restrict==me
            wins[state]='P2' if turn else 'P1'
            depth[state]=0
    remaining=set(states)-wins.keys()
    while remaining:
        updates={}
        for state in remaining:
            choices=graph[state]
            me='P1' if state[-1] else 'P2'
            them='P2' if me=='P1' else 'P1'
            good=[depth[ch] for _,ch in choices if wins.get(ch)==me]
            if good:
                updates[state]=me,1+min(good)
            elif all(wins.get(ch)==them for _,ch in choices):
                updates[state]=them,1+max(depth[ch] for _,ch in choices)
        if not updates:
            break
        for state,(win,t) in updates.items():
            wins[state]=win
            depth[state]=t
        remaining-=updates.keys()
    for state in remaining:
        wins[state]='D'
    for state,choices in graph.items():
        me='P1' if state[-1] else 'P2'
        them='P2' if me=='P1' else 'P1'
        result=me if any(wins[ch]==me for _,ch in choices) else them if all(wins[ch]==them for _,ch in choices) else 'D'
        assert wins[state]==result
    return wins,depth,graph


def inspect(path,history=None):
    (w,h,k),start,states=adjacency(path)
    wins,depth,graph=solve_phase(states)
    assert all(wins[s]==stand for s,(stand,_,_) in states.items())
    print(f'{w}x{h}/{k}  {len(states)} positions checked. Opening winner {wins[start]}.')
    if history is not None:
        key=start
        for name in history:
            if isinstance(key,str) or name[-1] in 'hv' or name not in states[key][1]:
                raise ValueError(f'Expected a legal nonterminal pawn move, got {name}')
            key=states[key][2][name]
        if isinstance(key,str):
            raise ValueError('The position is terminal')
        stand,choices,_=states[key]
        print('After',*history,'P1 to move' if key[-1] else 'P2 to move','winner',stand)
        for outcome in ('P1','P2','D'):
            moves=[m for m,v in choices.items() if v==outcome]
            if moves:
                print(outcome,*moves)
        return
    winner=wins[start]
    for policy,player,advance in [('ordinary',None,False),('wait',winner,False),('advance',winner,True)]:
        results,times,choices=solve_phase(states,player,advance)
        success=results[start]==winner
        print(' ',policy,'succeeds' if success else 'fails',end='')
        if success:
            print(', first wall or win by ply',times[start],end='')
            s=start
            line=[]
            while not isinstance(s,str):
                name,s=next((m,c) for m,c in choices[s] if results[c]==winner and times[c]+1==times[s])
                line.append(name)
            print(', example',' '.join(line))
        else:
            print()
    # Report every winning move during the central race.
    s=start
    history=[]
    while not isinstance(s,str):
        p,q,turn=s
        mover='P1' if turn else 'P2'
        if mover==wins[s]:
            print(' ', ' '.join(history) or 'start',mover,'winning moves',
                  *[m for m,win in states[s][1].items() if win==mover])
        name=next(m for m in states[s][1] if m[-1] not in 'hv' and
                  (cell(m)[1]>p[1] if turn else cell(m)[1]<q[1]))
        s=states[s][2][name]
        history.append(name)


def response_table(path):
    """Count all replies to straight pawn advances until P2 places the first wall."""
    options,w,h,k,grid,walls=load(path)
    seen={}
    def explore(p,q,turn,sequence):
        value,moves=options(p,q,turn)
        if value!='P1':
            return False
        for name,value in moves.items():
            if name in walls:
                if not turn:
                    if value!='P1':return False
                    key=(p,q,name)
                    if key not in seen:
                        seen[key]=[sequence,0]
                    seen[key][1]+=1
                continue
            z=cell(name)
            if turn:
                if z[1]<=p[1]:continue
                if value!='P1':return False
                if z[1]<h-1 and not explore(z,q,False,sequence+[name]):return False
            elif not z[1] or not explore(p,z,True,sequence+[name]):
                return False
        return True
    if not explore((w//2,0),(w//2,h-1),True,[]):
        print(f'{w}x{h}/{k} Straight P1 play can lose or draw.')
        return
    pairs=None
    two=Path('results/supplies/6-12.pair')
    if (w,h,k)==(6,6,6) and two.exists():
        from pairwalls import Pairs
        pairs=Pairs(two)
    need=blocked=losing=0
    for (p,q,wall),(history,visits) in sorted(seen.items()):
        winner,choices=options(p,q,True,wall)
        assert winner=='P1'
        good=[name for name,win in choices.items() if win==winner]
        up=[name for name in choices if cell(name)[1]>p[1]]
        advancing=[name for name in up if name in good]
        order=lambda m:(-cell(m)[1],-cell(m)[0])
        pick=sorted(good,key=order)[0] if good else ''
        if not good:
            need+=1
            if (w,h,k,label(p),label(q),wall)==(6,6,5,'d5','d4','c5h'):
                # Both the conditional win and the shortest time are verified
                # by the pair of certificates checked in test_firstwall.py.
                assert history==['d2','d5','d3','d4','d5'] and visits==1
                pick='c4h'
            elif pairs is not None:
                # The two-wall table gives the outcome with P2 to play.
                assert label(p) in ('d3','d5')
                pick='c1h' if label(p)=='d3' else 'c4h'
                assert pick in pairs.recommend(p,q,wall,k)
        if not up:blocked+=1
        elif not advancing:losing+=1
        yield [w,h,k,label(p),label(q),wall,pick,' '.join(sorted(good,key=order)),
               ' '.join(up),visits,' '.join(history)]
    total=sum(n for _,n in seen.values())
    print(f'{w}x{h}/{k} {len(seen)} distinct situations after {total} first-wall histories. '
          f'Forward blocked in {blocked}, legal with no winning advance in {losing}. '
          f'A wall reply is necessary in {need}.')


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('position',type=Path,nargs='?',help='OP1 table to query')
    parser.add_argument('history',nargs='*',help='pawn moves leading to the position')
    parser.add_argument('--replies',type=Path,help='write the decisions after straight play')
    args=parser.parse_args()
    if args.replies:
        if args.history:
            parser.error('the reply table covers all straight histories')
        sources=[args.position] if args.position else sorted(Path('results').glob('*.op1'))
        with args.replies.open('w',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(('width height walls_each P1 P2 first_wall recommendation '
                             'winning_pawn_moves legal_advances histories example_before_wall').split())
            for path in sources:
                writer.writerows(response_table(path))
    elif args.position:
        inspect(args.position,args.history)
    else:
        for path in sorted(Path('results').glob('*.op1')):
            inspect(path)


if __name__=='__main__':
    main()
