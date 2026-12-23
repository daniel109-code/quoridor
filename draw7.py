#!/usr/bin/env python3
"""Verify pairs of unbounded defenses, then follow their moves into a draw."""
from argparse import ArgumentParser
from pathlib import Path
from array import array
import csv,hashlib,re,struct,subprocess as sp
from replay import replay

BASE='d2 d6 d3 d5 c1v d4 d5'.split()
LINES={'c5h':BASE+['c5h','e5'],'d5h':BASE+['d5h','c5']}
SIDE='d2 d6 d3 d5 a3v d4 d5'.split()
EXTRA={'a3v':SIDE+['d5h','d3h']}
MORE={'pivot-b1v':'d2 d6 d3 d5 b2h c5h c3 d4 d2h d5v b1v'.split(),
      'pair-f2h':'d2 d6 d3 d5 b2h c5h d4 d3 d2h e3 e4 e5h f2h'.split(),
      'pair-f3':'d2 d6 d3 d5 b2h c5h e3 e5 f2h e5h f3'.split(),
      'jump-e5h':'d2 d6 d3 d5 c3v e5h f2h d4 d5'.split(),
      'outside-c3':'c1 d6 c5v d5 d4h e5 c2 f4v f3h c3h c3'.split()}
def check(ok,*details):
    if not ok:raise ValueError(details)

def encode(v,who):
    x=ord(v[0])-97
    y=int(v[1])-1
    n=7 if len(v)==2 else 6
    i=x+n*(y if who==1 else n-1-y)
    return (128+i) if n==7 else i+64*(v[-1]=='v')

def decode(i,who):
    n=7 if i>=128 else 6
    j=i-128 if n==7 else i%64
    v=chr(97+j%n)+str((j//n+1) if who==1 else (n-j//n))
    if n==6:v+='v' if i>=64 else 'h'
    check(encode(v,who)==i)
    return v

def state(history,who=1):
    pawn=['d1','d7'];left=[5,5];h=v=0
    for j,m in enumerate(history):
        if len(m)==2:pawn[j%2]=m
        else:
            i=encode(m,who)
            left[j%2]-=1
            if i>=64:v|=1<<(i-64)
            else:h|=1<<i
    return (encode(pawn[who-1],who)-128,encode(pawn[2-who],who)-128,
            int(len(history)%2==who-1),left[2-who],left[who-1],h,v)

header=struct.Struct('<IBBBbBBh4Q')
link=struct.Struct('<BI')
word=struct.Struct('<I')
class Tape:
    def __init__(self,src,checker,who,history):
        # The C++ consumer performs the proof check. None of the following
        # choice extraction is used to establish a defensive claim.
        if src.exists():data=src.read_bytes()
        else:data=sp.check_output(['zstd','-qdc',str(src)+'.zst'])
        r=sp.run([checker],input=data,capture_output=True,check=True)
        line=','.join(str(encode(m,who)) for m in history)
        m=re.fullmatch(f'ACCEPT_DEFENSE 7x7 stock=5 target=P{who} NEVER_FORCED records=([0-9]+) line={line}\n',r.stdout.decode())
        check(m and b'left=0 finite=0' in r.stderr,src,r.stdout)
        self.n=int(m[1]);self.who=who;self.sha=hashlib.sha256(data).hexdigest()
        print(src,who,self.n,'checked. SHA256',self.sha,flush=True)
        # Reconstruct the surviving graph. Keep byte positions instead of
        # mutable slot IDs so a reused slot cannot change an earlier edge.
        slot=array('I',[0])
        b=bytearray(data)
        off=b.index(10)+1
        for _ in range(self.n):
            k=word.unpack_from(b,off)[0]
            p=off+56
            for j in range(b[off+55]):
                i=word.unpack_from(b,p+1)[0]
                word.pack_into(b,p+1,slot[i])
                p+=5
            if k==len(slot):slot.append(off)
            else:slot[k]=off
            off=p+1+b[p]
        zero,last,n=struct.unpack_from('<IIQ',b,off)
        check(not zero and n==self.n and off+16==len(b))
        self.at=slot[last];self.data=b;self.prior=[]
    def supports(self,addr,pos):
        x,y,t,r,c,h,v=pos
        _,u,z,turn,d,a,b,m,onH,onV,offH,offV=header.unpack_from(self.data,addr)
        rival=int.from_bytes(self.data[addr+44:addr+55],'little')
        return (d==-120 and (u==x or rival>>x&1) and z==y and t==turn and a<=r and b>=c and
                not (onH&~h or onV&~v or offH&h or offV&v))
    def focus(self,history):
        pos=state(history,self.who)
        check(self.supports(self.at,pos),pos)
        if self.action()==-110:
            # Follow an ancestor that supports this repeated position.
            self.at=next(i for i in reversed(self.prior) if self.supports(i,pos))
        check(self.action() not in (-110,-2))
    def action(self):
        return header.unpack_from(self.data,self.at)[7]
    def choose(self):
        check(self.data[self.at+6]==0)
        return decode(self.action(),self.who)
    def advance(self,history):
        code=encode(history[-1],self.who)
        p=self.at+56;pos=state(history,self.who)
        steps=[link.unpack_from(self.data,p+5*j) for j in range(self.data[p-1])]
        for a,b in sorted(steps,key=lambda pair:pair[0]!=code):
            if self.supports(b,pos):
                self.prior.append(self.at)
                self.at=b
                return
        raise ValueError('No explicit continuation',history,self.who,self.at,self.action())

def show(base,history,options):
    replay(7,7,5,1,history,complete=False)
    tapes={who:Tape(options.folder/f'7-7-5-draw.{base}-{who}.live.qb',options.verify,who,history) for who in [1,2]}
    if options.check_only:return
    seen={}
    history=list(history);rows=[]
    while state(history) not in seen:
        check(len(history)<512)
        seen[state(history)]=len(history)
        for t in tapes.values():t.focus(history)
        player=1+len(history)%2
        m=tapes[3-player].choose()
        history.append(m)
        replay(7,7,5,1,history,complete=False)
        rows.append([base,len(history),player,m,*[t.at for t in tapes.values()]])
        if state(history) not in seen:
            for t in tapes.values():t.advance(history)
    start=seen[state(history)]
    print('Draw after',*history[:start],'repeat',*history[start:],flush=True)
    return rows

if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    p.add_argument('--folder',type=Path,default=Path('certificates'))
    p.add_argument('--csv',type=Path)
    p.add_argument('--check-only',action='store_true')
    p.add_argument('--extra',action='store_true',help='check the a3v example instead of the c1v examples')
    p.add_argument('--more',action='store_true',help='check the additional pairs of drawing strategies')
    opt=p.parse_args()
    check(not (opt.more and opt.extra))
    rows=[]
    for base,moves in (MORE if opt.more else EXTRA if opt.extra else LINES).items():
        rows.extend(show(base,moves,opt) or [])
    if opt.csv:
        check(rows)
        with opt.csv.open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['line' if opt.more else 'wall_at_ply_5' if opt.extra else 'P2_at_ply_8','ply','player','move','P1_target_byte','P2_target_byte'])
            w.writerows(rows)
