"""Cross-check unequal wall inventories against exact reachable game graphs."""
from pathlib import Path
import argparse
import subprocess as sp
import tempfile
from validate import solve


def test(folder, versions=()):
    engines=[folder/'verify', *(folder/v for v in versions)]
    queries = openings = roots = positions = bad = reduced = 0
    flags = ('--bits 11 --slots 16 --order --forward-hints --local --shift --sibling '
             '--trim --exclude --bulk 1 --trim-steps --trim-routes --bounce 3 '
             '--colors 7 --rebut 15 --refuge 15 --fuse 3 --proof -').split()
    def read(data, expected):
        for exe in engines:
            proc=sp.run([exe],input=data,capture_output=True)
            assert (proc.returncode==0)==bool(expected), (exe,expected,proc.stdout,proc.stderr)
            if expected:
                assert proc.stdout.startswith(expected), (exe,expected,proc.stdout)
    for w,h,lo,hi in [(2,4,0,1),(3,3,1,2),(3,4,0,2),(4,3,1,2),(4,4,0,1),(5,5,0,1)]:
        for a,b in [(lo,hi),(hi,lo)]:
            graph,_,first,value,length,_ = solve(w,h,a,b)
            positions+=len(graph)
            roots+=1
            for move,i in [('',0),*first.items()]:
                if length[i]==0:
                    continue
                openings+=int(bool(move))
                for p in (1,2):
                    t=int(bool(move))
                    winner=(1+t if value[i]>0 else 2-t if value[i]<0 else 0)
                    d=(length[i]+1)//2 if p==winner else 5
                    for yes in ([True,False] if p==winner and d>1 else [p==winner]):
                        depth=d-int(not yes and p==winner)
                        us=int(p==1+t)
                        assert ((p==winner) and (length[i]<=2*depth-us))==yes
                        cmd=[folder/'streamwide', *map(str,(w,h,hi,p,depth,depth)),
                             '--target-stock',str((a,b)[p-1]),'--opponent-stock',str((a,b)[2-p]),
                             *flags]
                        if yes:cmd+=['--positive','--loop']
                        if move:cmd+=['--line',move]
                        cert=sp.run(cmd,capture_output=True)
                        assert cert.returncode==0,(cmd,cert.stderr)
                        tape=cert.stdout
                        head,body=tape.split(b'\n',1)
                        label='ACCEPT_ODDS_BRANCH' if move else 'ACCEPT_ODDS'
                        sign='WIN' if yes else 'NO_WIN_WITHIN_BOUND'
                        bound=f'turns_left={depth}' if move else f'plies={2*depth-us}'
                        expected=f'{label} {w}x{h} stocks={a},{b} target=P{p} {bound} {sign} '.encode()
                        read(tape,expected)
                        queries+=1
                        if move and not (len(move)==3 and a and not b):
                            continue
                        fields=head.split()
                        assert fields[0]==b'QP9' and fields[6:8]==[str(a).encode(),str(b).encode()]
                        for x,y in [(hi,hi),(-1,hi),(hi,-1),(hi+1,lo),(lo,lo)]:
                            read(b' '.join(fields[:6]+[str(x).encode(),str(y).encode()]+fields[8:])+b'\n'+body,None)
                            bad+=1
                        if move:
                            # P1 played a wall with a positive stock. Swapping the stocks
                            # makes that move impossible, even if the remaining proof fits.
                            read(b' '.join(fields[:6]+fields[7:8]+fields[6:7]+fields[8:])+b'\n'+body,None)
                            bad+=1
                        elif yes:
                            with tempfile.TemporaryDirectory() as work:
                                idx=Path(work)/'index'
                                sp.run([folder/'reduce','mark',idx],input=tape,check=True,capture_output=True)
                                compact=sp.run([folder/'reduce','copy',idx],input=tape,check=True,capture_output=True)
                                read(compact.stdout,expected)
                                reduced+=1
    print(f'PASS {roots} unequal games, {positions} reachable states, {openings} nonterminal openings, '
          f'{queries} claims, {reduced} reductions, {bad} invalid headers rejected by {len(engines)} checker(s).')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bin',type=Path,default=Path('build'))
    parser.add_argument('versions',nargs='*')
    args=parser.parse_args()
    test(args.bin,args.versions)
