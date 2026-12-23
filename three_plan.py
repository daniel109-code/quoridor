#!/usr/bin/env python3
"""Check a strategy for P2 after P1 moves only the pawn for three turns.

The search supplies legal histories and a collection of partial proof streams.
Every direct conclusion is obtained from the separate checker. Every other
conclusion is expanded into a move by P2 and every possible P1 reply.
"""
import argparse,csv,hashlib,json,re,subprocess as sp,sys,tempfile
from pathlib import Path
from collections import Counter,defaultdict
from dataclasses import dataclass
from extensions import request_lines
from seven_order import play,check,audit,CELLS,WALLS
from seven_progress import reflected
from order_gate import finish_now
from replay import replay
from pawnfront import tree,finish
from proof_batches import measure

def reflect(line):
    return tuple(map(reflected,line))

@dataclass(frozen=True)
class Fact:
    turns:int
    action:str
    file:str
    record:int
    line:tuple

class Facts:
    def __init__(self):
        self.by_state={}
        self.amount=0
        self.files=0

    def put(self,s,d,action,file,record,line):
        check(d>=1)
        for state,move in [(s,action),(s.flip(),reflected(action))]:
            ref=self.by_state.get(state)
            r=Fact(d,move,file,record,line)
            if ref is None or ref.turns>d:self.by_state[state]=r

    def register(self,line,move,file,number,deadline):
        s=play(line)
        check(s.who==len(line)%2 and 0<deadline<=180 and deadline%2==0)
        d=deadline//2-len(line)//2
        replay(7,7,5,2,line,complete=False)
        self.put(s,d,move,file,number,line)
        if move:
            check(s.who and move in WALLS.keys()|CELLS.keys())
            terminal=move in finish_now(s)
            replay(7,7,5,2,[*line,move],complete=terminal)
            if not terminal:
                child=s.apply(move)
                check(child is not None and not child.who and not finish_now(child))
                self.put(child,d-1,'',file,number,(*line,move))

    def load(self,folder,verifier,*,target=60,draft=False):
        for path in sorted(folder.glob('*.qb.zst')):
            stem=path.name[:-7]
            file=folder/(stem+'.lines')
            if not file.exists():continue
            keys=list(request_lines(file))
            check(len(keys)==len(set(keys)) and keys)
            # Only scheduling may use the cache. An actual proof always
            # streams every claim through the requested checker.
            if draft:
                loc=Path('scratch','verified_batches')
                loc.mkdir(exist_ok=True,parents=True)
                stat=path.stat()
                ident=(path.resolve(),stat.st_size,stat.st_mtime_ns,target,keys)
                name=loc/(hashlib.sha256(repr(ident).encode()).hexdigest()+'.json')
            if draft and name.exists():
                n,data=json.loads(name.read_text())
                verified=[(tuple(line),m,None,i,d) for line,m,i,d in data]
            else:
                verified,n=measure(path,keys,verifier,target=target)
                if draft:
                    data=[(line,m,i,d) for line,m,_,i,d in verified]
                    with tempfile.NamedTemporaryFile(mode='w',dir=loc,delete=False) as out:
                        json.dump((n,data),out)
                    Path(out.name).replace(name)
            check(len(verified)==len(keys),'unconfirmed query',path,len(verified),len(keys))
            for line,move,_,number,deadline in verified:
                self.register(line,move,str(path),number,deadline)
            self.files+=1
            self.amount+=n
            print(path.name,n,'claims,',len(keys),'cases',flush=True)

    def branch(self,key,verifier,*,draft=False,engine_folder=Path('build/seven')):
        """Check a win after a P2 move or check P2's choice at an odd prefix."""
        from branches import inventory
        entry,=[e for e in inventory if e.key==key]
        path=tuple(entry.line.split())
        n,k,p,end,d=entry.request()
        check((n,k,p)==(7,5,2) and entry.win and end<=60)
        odd=len(path)%2
        check(path and 2*d==end-len(path)+odd)
        line,move=(path,entry.reply) if odd else (path[:-1],path[-1])
        packed=Path('certificates',key+'.live.qb.zst')
        if draft:
            row=entry.row()
            source=row[10];total=int(row[9])
        elif not packed.exists():
            # With an even prefix the last P2 move appears directly in
            # the checked header. Rebuild and check the whole proof stream.
            check(not odd,'need a checked move from an archived proof',key)
            with entry.solver(engine_folder) as solver:
                total=entry.check_stream(engine_folder,solver,verifier=verifier)
            source=Path('results',f'proof-{key}.raw.sha256')
        else:
            from first_reuse import requests,read_transcript
            source=packed
            with tempfile.TemporaryDirectory() as work:
                query=Path(work)/'query'
                messages=Path(work)/'reply'
                cmd=[verifier]
                if odd:
                    requests(query,[path],end)
                    cmd+=['--lookup',query]
                with messages.open('wb') as log,sp.Popen(['zstd','-qdc',source],stdout=sp.PIPE) as unzip:
                    status=sp.run(cmd,stdin=unzip.stdout,stdout=sp.PIPE,stderr=log if odd else None,check=True)
                    unzip.stdout.close()
                    check(unzip.wait()==0)
                verified=re.fullmatch(entry.expected(),status.stdout.decode().strip())
                check(verified,source)
                total=int(verified[1])
                if odd:
                    (seq,selected,_,num,when),=read_transcript(messages,[path],end,complete=True)
                    check(seq==path and selected and selected==move and 0<num<=total and when<=end)
                    total_record=num
        self.register(line,move,str(source),total_record if odd and not draft else total,end)
        self.files+=1
        self.amount+=total
        print(key,total,'claims, P2 plays',move,flush=True)

    def direct(self,s,left):
        r=self.by_state.get(s)
        if r and r.turns<=left:return r

    def match(self,s,left):
        # If it was P1's move in a checked proof, P1 could have played
        # any legal reply. Undo one wall or step and test that antecedent.
        if r:=self.direct(s,left):return r,'direct'
        if not s.who:return
        if s.stock[0]<5:
            for j in s.walls:
                p=type(s)(s.pawns,(s.stock[0]+1,s.stock[1]),0,tuple(w for w in s.walls if w!=j))
                if r:=self.direct(p,left):
                    check(p.apply(j)==s)
                    return r,'earlier P1 wall '+j
        z=s.pawns[0]
        x,y=CELLS[z]
        for j,(a,b) in CELLS.items():
            if b==6 or j in s.pawns or abs(a-x)+abs(b-y)>2:continue
            p=type(s)((j,s.pawns[1]),s.stock,0,s.walls)
            if (r:=self.direct(p,left)) and p.apply(z)==s:return r,'earlier P1 step '+j
        # Reach an already verified P1 turn with a P2 step.
        for j in CELLS:
            t=s.apply(j)
            if t and (r:=self.direct(t,left-1)):return r,'P2 to same position '+j

def four(facts,verifier,draft):
    plan=Path('four7.csv')
    if not draft:
        with tempfile.TemporaryDirectory() as work:
            output=Path(work)/'plan.csv'
            cmd=[sys.executable,'pawnfront.py','--verify',verifier,'--after','8','--folder','certificates/wait-four','--audit','--exchange']
            for name in ['b3','c4','c2']:
                cmd+=['--branch','certificates/7-7-5-60.'+name+'-final.live.qb.zst']
            cmd+=['--prior-54','certificates/7-7-5-54.c3-c4-d3.part.qb.zst','--plan',output]
            sp.run(cmd,check=True)
            check(output.read_bytes()==plan.read_bytes(),'four-move proof table mismatch')
    else:
        print('DRAFT. The four-turn result is being assumed for scheduling only.')
    # The above proves the late-wall part and the pawn-only continuation.
    for row in csv.DictReader(plan.open()):
        path=tuple(row['prefix'].split())
        check(len(path) in (9,11))
        facts.register(path,row['P2'],row['proof'],int(row['record'] or 0),60)

class Plan:
    def __init__(self,facts,choices=(),split=9,auditing=False,deadline=60):
        check(0<deadline<=180 and deadline%2==0)
        self.deadline=deadline
        self.facts=facts
        self.split=split
        self.choices={}
        self.auditing=auditing
        self.memo={}
        self.unsolved={}
        self.actions=Counter()
        self.rows=[]
        self.edges=0
        self.classes=Counter()
        for line in choices:
            source=play(line[:-1])
            check(source.who and not finish_now(source) and source.apply(line[-1]) is not None,line)
            for path in (line,reflect(line)):
                q=play(path[:-1]); self.choices[(len(line)-1,q)]=path[-1]

    def response(self,line,s):
        if (m:=self.choices.get((len(line),s))):return m
        if len(line)>=self.split:return
        if s.pawns[1]=='d4':
            if 'c3h' in s.walls:return 'e4'
            if 'd3h' in s.walls:return 'c4'
        x,y=s.pawns[1]
        m=x+str(int(y)-1)
        if m==s.pawns[0]:m=x+str(int(y)-2)
        if m in CELLS and s.apply(m):return m

    def verify(self,line,s):
        check(s.who and len(line)%2==1 and len(line)<self.deadline)
        key=len(line),s.normal()
        if key in self.memo:return self.memo[key]
        if self.auditing:
            check(play(line)==s)
            replay(7,7,5,2,line,complete=False)
        left=(self.deadline-len(line)+1)//2
        support='';record='';prior='';m=''
        if wins:=finish_now(s):
            m=wins[0]
            replay(7,7,5,2,[*line,m])
            kind='goal';answer=True
        elif found:=self.facts.match(s,left):
            r,kind=found
            if kind=='direct':m=r.action
            if kind.startswith('P2 to same'):
                m=kind.split()[-1]
                replay(7,7,5,2,[*line,m],complete=False)
            support=r.file;record=r.record;prior=' '.join(r.line)
            answer=True
        elif (move:=self.response(line,s)) and s.apply(move) and not finish_now(s.apply(move)):
            m=move
            check(left>1)
            t=s.apply(move)
            check(t is not None and not t.who and not finish_now(t),'P1 could win immediately',line,m)
            replay(7,7,5,2,[*line,m],complete=False)
            replies=list(t.legal())
            check(replies)
            if self.auditing:
                check(not finish((*line,m),1))
                check(len(replies)==audit(t,(*line,m)))
            answer=True
            self.edges+=len(replies)
            self.actions[len(line),m]+=1
            for n,q in replies:answer=self.verify((*line,m,n),q) and answer
            kind='all replies' if answer else 'incomplete replies'
        else:
            answer=False;kind='missing';self.unsolved[key]=line
        self.memo[key]=answer
        self.rows.append([' '.join(line),m,kind,support,record,prior])
        self.classes[kind.split()[0]]+=1
        return answer

    def run(self,selected=None):
        check(self.deadline==60)
        data=tree(self.auditing)[0]
        roots={(p,s):paths[0] for (p,s),paths in data.items() if p==7}
        check(len(roots)==360)
        if selected is not None:
            wanted={(len(x),play(x).normal()):x for x in selected}
            check(wanted.keys()<=roots.keys())
            roots=wanted
        solved=0
        for line in roots.values():
            if self.verify(line,play(line)):solved+=1
        print('First walls on turn seven covered',solved,'of',len(roots))
        print('Distinct positions',len(self.memo),'expanded replies',self.edges,'classes',dict(self.classes))
        print('Selected moves',dict(self.actions))
        print('Open leaves',len(self.unsolved),dict(Counter((p,len(s.walls)) for p,s in self.unsolved)),flush=True)
        check((not self.unsolved)==(solved==len(roots)))
        return not self.unsolved

    def save(self,out,queue):
        if queue:
            queue.write_text(''.join(' '.join(t)+'\n' for t in self.unsolved.values()))
        if out:
            with out.open('w') as f:
                w=csv.writer(f,lineterminator='\n')
                w.writerow(['position','P2','reason','file','record','reference'])
                w.writerows(sorted(self.rows))

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    arg.add_argument('--folder',type=Path,nargs='*',default=[Path('certificates/three-60')])
    arg.add_argument('--choices',nargs='*',type=Path,default=[])
    arg.add_argument('--branch',nargs='*',default=[])
    arg.add_argument('--selected',nargs='+',type=Path)
    arg.add_argument('--split',type=int,default=9)
    arg.add_argument('--draft',action='store_true',help='assume the four-move result while scheduling')
    arg.add_argument('--csv',type=Path)
    arg.add_argument('--queue',type=Path)
    opt=arg.parse_args()
    facts=Facts()
    four(facts,opt.verify,opt.draft)
    for key in opt.branch:facts.branch(key,opt.verify,draft=opt.draft)
    for folder in opt.folder:facts.load(folder,opt.verify,draft=opt.draft)
    print('Checked extra streams',facts.files,'and claims',facts.amount)
    plan=Plan(facts,[line for path in opt.choices for line in request_lines(path)],opt.split,not opt.draft)
    ok=plan.run([line for path in opt.selected for line in request_lines(path)] if opt.selected else None)
    plan.save(opt.csv,opt.queue)
    if not ok or opt.draft or opt.selected:raise SystemExit(3)
    print('Complete. P2 wins by ply 60 if P1 uses only pawn moves on the first three P1 turns.')
if __name__=='__main__':main()
