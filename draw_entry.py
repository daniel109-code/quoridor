#!/usr/bin/env python3
"""Check all moves after d2 d6 d3 d5, then c1v or a3v and d4."""
import argparse,csv,json,re,subprocess as sp
from pathlib import Path
from seven_order import play,audit,check
from draw7 import Tape,encode,BASE,SIDE
from replay_draw import regenerate
import replay_set

def defense(path,checker,who,history):
    z=sp.Popen(['zstd','-qdc',path],stdout=sp.PIPE)
    r=sp.run([checker],stdin=z.stdout,capture_output=True)
    z.stdout.close()
    check(z.wait()==0 and r.returncode==0,r.stderr[-250:])
    line=','.join(str(encode(m,who)) for m in history)
    m=re.fullmatch(f'ACCEPT_DEFENSE 7x7 stock=5 target=P{who} NEVER_FORCED records=([0-9]+) line={line}\n',r.stdout.decode())
    check(m and b'left=0 finite=0' in r.stderr,path,r.stdout)
    print(path,who,m[1],'checked',flush=True)
    return int(m[1])

def run(opt):
    line=SIDE if opt.wall=='a3v' else BASE
    prefix=tuple(line[:-1])
    s=play(prefix)
    legal=dict(s.legal())
    check(audit(s,prefix)==len(legal)==(72 if opt.wall=='a3v' else 73) and s.who==0)
    rows={};n=0
    for folder in (opt.wall+'-replies',opt.wall+'-replies-2'):
        path=opt.recipes/folder
        meta=json.loads((path/'recipe.json').read_text())
        check(meta.get('stock',5)==5 and meta['target']==60 and meta['sign']==1)
        data,used=replay_set.run(opt,path)
        n+=used
        for trial,move,file,num,end in data:
            check(trial[:-1]==prefix and trial[-1] in legal and trial[-1] not in rows)
            check(end<=60 and end%2==0 and move and legal[trial[-1]].apply(move))
            rows[trial[-1]]=('P2 win',end,move,str(file),num)
    check(set(legal)-rows.keys()=={'d5'})
    f=opt.folder/f'7-7-5-noloss.{opt.wall}-1.live.qb'
    tape=Tape(f,opt.verify,1,line)
    tape.focus(line)
    wall=tape.choose()
    check(wall==('d5h' if opt.wall=='a3v' else 'c5h') and legal['d5'].apply(wall))
    n+=tape.n
    if opt.wall=='a3v':
        g=Path('results/proof-7-7-5-noloss.a3v-2.raw.sha256')
        n+=regenerate(line,2,opt.forever,opt.verify,255000000)
    else:
        g=opt.folder/'7-7-5-noloss.c1v-2.live.qb.zst'
        n+=defense(g,opt.verify,2,line)
    rows['d5']=('Draw','',wall,str(f)+'.zst and '+str(g),'root of each')
    check(rows.keys()==legal.keys())
    if opt.csv:
        with opt.csv.open('w') as stream:
            out=csv.writer(stream,lineterminator='\n')
            out.writerow(['after','P1 move','result','P2 wins by ply at latest','P2 response','evidence','record'])
            for m in legal:out.writerow([' '.join(prefix),m,*rows[m]])
    print('ACCEPT',*prefix,f'DRAW. Only d5 holds. All other {len(legal)-1} moves lose to P2 by ply 60.')
    print(f'All {len(legal)} legal moves checked.',n,'records.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--verify',type=Path,default=Path('build/verifyboth'))
    p.add_argument('--wall',choices=('a3v','c1v'),default='c1v')
    p.add_argument('--forever',type=Path,default=Path('build/forever'))
    p.add_argument('--engine',type=Path,default=Path('build/seven/streamwide'))
    p.add_argument('--folder',type=Path,default=Path('certificates'))
    p.add_argument('--recipes',type=Path,default=Path('recipes'))
    p.add_argument('--csv',type=Path)
    run(p.parse_args())
