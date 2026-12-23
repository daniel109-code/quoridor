#!/usr/bin/env python3
"""Use the last claim in a reduced QP7 proof to certify a different approach.

Consumes a binary stream on stdin. The output must go through the ordinary
independent verifier. This transformation is not a trusted part of the proof.
"""
import argparse,sys,struct
from seven import decode,check
from seven_order import play,CELLS,WALLS
from replay import replay

CODE={decode(i,2):i for i in [*range(36),*range(64,100),*range(128,177)]}
FULL=(1<<36)-1
REC=struct.Struct('<IBBBbBBhQQQQQ3sBBIB')
TAIL=struct.Struct('<IIQ')

def write(data,target,earlier,move,later,new_move):
    old=tuple(earlier.split())
    new=tuple(later.split())
    check(len(old)%2==len(new)%2==1)
    check(move in CELLS and new_move in CELLS)
    check(target%2==0 and target>len(new))
    depth=target//2-len(new)//2
    for p,r in [(old,move),(new,new_move)]:
        replay(7,7,5,2,[*p,r],complete=False)
    initial=play(old)
    final=play(new)
    check(initial.apply(move)==final.apply(new_move))
    check(initial.apply(move) is not None)
    inp=data.readline(512).decode('ascii').split()
    check(inp[:5]==['QP7','7','7','5','2'] and int(inp[6])==len(old)-1)
    check(list(map(int,inp[7:]))==[CODE[m] for m in old[:-1]])
    output=sys.stdout.buffer
    output.write((' '.join(map(str,['QP7',7,7,5,2,depth,len(new),*(CODE[x] for x in new)]))+'\n').encode())
    tail=b''
    while (part:=data.read(1048576)):
        part=tail+part
        split=max(0,len(part)-REC.size-TAIL.size)
        output.write(part[:split])
        tail=part[split:]
    check(len(tail)==REC.size+TAIL.size)
    zero,last,count=TAIL.unpack_from(tail,REC.size)
    check(zero==last==0 and count>=2)
    slot,x,y,turn,t,r,c,act,h,v,u,w,rivals,hi,children,label,link,path=REC.unpack_from(tail)
    check(slot and turn==1 and 0<t<=depth and children==1 and path==0 and act==label==CODE[move])
    check(CODE[initial.pawns[1]]==128+x)
    check(CODE[initial.pawns[0]]==128+y or rivals&(1<<(CODE[initial.pawns[0]]-128)))
    check(initial.stock[0]<=c and initial.stock[1]>=r)
    def walls(p):
        return tuple(sum(1<<(CODE[i]%64) for i in p.walls if i[2]==side) for side in 'hv')
    H,V=walls(initial)
    check((h&~H)|(v&~V)|(u&H)|(w&V)==0)
    H,V=walls(final)
    x=CODE[final.pawns[1]]-128
    y=CODE[final.pawns[0]]-128
    output.write(REC.pack(slot,x,y,1,depth,final.stock[1],final.stock[0],CODE[new_move],H,V,FULL^H,FULL^V,1<<y,b'\0'*3,1,CODE[new_move],link,0))
    output.write(TAIL.pack(0,slot,count))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ply',type=int)
    parser.add_argument('source')
    parser.add_argument('destination')
    args=parser.parse_args()
    a,m=args.source.rsplit(' ',1)
    b,z=args.destination.rsplit(' ',1)
    write(sys.stdin.buffer,args.ply,a,m,b,z)
