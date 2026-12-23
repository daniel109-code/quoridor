"""Phrase-level captions with deliberate splits, board notation and chapter metadata."""
import re
from edit import cut
from timeline import CHAPTERS,Path,FPS
tl=cut()
# Where a spoken line spans cues, boundaries correspond to source words.
breaks={
'puzzle':{1:['Or spend']},
'title':{1:['Six answers'],2:['Then I']},
'rules':{0:['Orange heads'],1:['or put'],2:['Both players']},
'jump':{1:['and suddenly']},
'proof':{2:['Even the']},
'scale':{0:['and ten'],1:['Even ignoring',"that's nearly"]},
'frontier':{1:['whenever different'],2:['eliminated']},
'flood':{0:['Flood'],2:['Now testing']},
'mirror':{0:['tried promising'],1:['starting with']},
'back':{2:['hands Green','Repeat until']},
'layers':{0:['the answer'],2:['with winners']},
'cut':{0:['If I can win'],1:['Green loses']},
'boundary':{0:['I recorded','and where','That preserves'],1:['On five']},
'storage':{0:['Over forty'],1:['I had']},
'pack':{0:['and recycled'],1:['squeezed repeated'],2:['One instruction','Checkpoints']},
'table':{1:['Thirty one','Thirty five']},
'six':{0:['Walk forward']},
'reason':{0:['What does']},
'lists':{0:['Walls that'],2:['then tested']},
'reuse':{0:['even several'],1:['Closing doors']},
'bits':{0:['One bit'],1:['checking the last']},
'hidden':{1:['Leave the']},
'detour':{0:['splitting'],1:['only placements']},
'swap':{0:['Watch these'],2:['and reversing']},
'distance':{0:['That gave']},
'contact':{0:['force jumps','sharing work'],1:['almost ninety','Every verdict']},
'race':{0:['a three step'],1:['Neither margin']},
'shuttle':{2:['After two','No neighboring']},
'reserve':{0:['Placing a wall'],2:['even that']},
'corridor':{3:['Three steps']},
'proxy':{0:['leaving'],1:['But skipping','gave over']},
'fence':{1:['One horizontal'],2:['Now the']},
'tactics':{0:['and tried']},
'votes':{0:['A distant'],1:['from fifty']},
'trials':{1:['The finalists']},
'chain':{0:['Extend']},
'failures':{0:['Trying previously','roughly doubled']},
'numbers':{0:['Tackle the']},
'check':{1:['and verify'],2:['and delayed','so abandoned']},
'trim':{0:['became just'],2:['It closes'],3:['against all']},
'loop':{1:['with every'],2:["That's a draw"]},
'exact':{0:['Orange wins'],1:['Another shows']},
'late':{0:['Suppose Green'],1:['collapsed into','Orange could']},
'hard':{2:['Orange can']},
'draft':{0:['against forty'],1:['Its combined'],2:['allowing for']},
'open':{1:['through turn'],2:['All three']},
'horizon':{0:['In the fastest','repeating a'],1:['If the same','skip those']},
'close':{0:['What would']},
}
substitutions=[
('two hundred and twenty six','226'),('five hundred and forty','540'),('forty four thousand','44,000'),('twenty two thousand','22,000'),('twenty thousand','20,000'),('seven thousand','7,000'),
('ninety eight percent','98%'),('three step lead','three-step lead'),
('three by nine','3×9'),('six by six','6×6'),('four by seven','4×7'),('five by five','5×5'),('seven by seven','7×7'),('nine by nine','9×9'),
('forty five','45'),('thirty two','32'),('thirty one','31'),('thirty five','35'),('forty two','42'),('fifty six','56'),('forty one','41'),('forty four','44'),('sixty nine','69'),('seventy two','72'),('seventy three','73'),('sixty one','61'),('sixty two','62'),('sixty four','64'),('forty eight','48'),('seventy five','75'),('forty nine','49'),('fifty two','52'),
('ninety','90'),('seventeen','17'),('fifteen','15'),('sixty','60'),('fifty','50'),('forty','40'),
('eight replies','8 replies'),('only ten need','only 10 need'),("turns on","turns on"),
]
def polish(q):
    for a,b in substitutions:q=re.sub(r'\b'+a+r'\b',b,q,flags=re.I)
    return q
# Manually spaced compounds and balanced lines. The rest are wrapped at clause boundaries.
def wrap(q):
    if len(q)<=39:return q
    a=q.split();best=9999;w=q
    for i in range(1,len(a)):
        first=' '.join(a[:i]);second=' '.join(a[i:])
        if max(len(first),len(second))>42:continue
        prior=a[i-1].lower();cur=a[i].lower()
        dist=.32*abs(len(first)-len(second))+.07*max(0,len(first)-len(second))
        if prior in ('a','an','the','is','by','in','to','this','that','these','of','and','on','are','how','i','my','it','at','one','can','would','have','both','with','per','each','two','for','every','any','will','just','your','his','were','from','those','or','if','be','more'):dist+=16
        if prior[-1].isdigit() and cur.startswith(('answer','turn','step','million','trillion','position','wall','placemen','opening','choice','bit','repl','terabyte','visit')):dist+=20
        if cur in ('is','and','or','but','across','to','for','if','with','where','whenever','that','can','could','would','while','on','as','in','when','then','at','by'):dist-=3.9
        if prior[-1] in '?!.,':dist-=8
        if cur[0].isupper() and prior[-1] in '.?!':dist-=6
        if min(len(first),len(second))<8:dist+=9
        if dist<best:best=dist;w=first+'\n'+second
    return w

def make_cues():
    data=[]
    for k,s in tl.items():
        for j,r in enumerate(s.rows):
            tx=r['text']
            parts=[0]
            for z in breaks.get(k,{}).get(j,[]):
                nn=len(tx[:tx.index(z)].split())
                assert nn>parts[-1]
                parts.append(nn)
            words=tx.split()
            parts.append(len(words))
            for n,m in zip(parts[:-1],parts[1:]):
                q=polish(' '.join(words[n:m]))
                a=s.picture(r['words'][n][0])-.092
                b=s.picture(r['words'][m-1][1])+.154
                data.append([a,b,q,k])
    # A few short phrases need an extra beat for reading.
    for number,adjustment in {19:.084,34:.15,72:.182,141:.103,142:.12,183:.225,230:-.14,231:.29}.items():
        data[number-1][0]+=adjustment
        data[number-2][1]=data[number-1][0]-.034
    data.append([tl['credits'].offset+1.9,597.29,'[Instrumental music fades]', 'credits'])
    for i,(a,b,q,k) in enumerate(data):
        an=data[i+1][0] if i<len(data)-1 else 599
        b=min(max(a+1.12,b),an-.034)
        if an-b<.28:b=an-.034
        data[i][1]=b
    return data
def hh(t):
    m=round(t*1000)
    return '%02d:%02d:%02d,%03d'%(m//3600000,m//60000%60,m//1000%60,m%1000)
def stamp(t):
    s=int(t)
    return '%02d:%02d'%(s//60,s%60)
def make_meta():
    out=[';FFMETADATA1','title=The Race to Solve Quoridor','comment=An animated explanation of the six table gaps, the search and its limits.','genre=Education','language=eng']
    rows=[(s.offset,CHAPTERS[k]) for k,s in tl.items() if k in CHAPTERS]
    cuts=[(x,rows[j+1][0] if j+1<len(rows) else 598,t)for j,(x,t) in enumerate(rows)]
    for a,b,t in cuts:
        out.extend(['[CHAPTER]','TIMEBASE=1/1000','START='+str(round(a*1000)),'END='+str(round(b*1000)),'title='+t])
    Path('chapters.ffmeta').write_text('\n'.join(out)+'\n')
    Path('parts.txt').write_text(''.join(f"file 'final/{s.index:02d}-{k}.mp4'\nduration {s.length:.9f}\n" for k,s in tl.items()))
    return '\n'.join(stamp(q[0])+' '+q[2] for q in cuts)
def write_subs():
    cues=make_cues()
    output=[]
    trace=[]
    special={}
    if Path('linebreaks.txt').exists():
        for line in Path('linebreaks.txt').read_text().splitlines():
            if line.strip():
                nr,w=line.split(' ',1)
                special[int(nr)]=w.replace('|','\n')
    for i,(a,b,q,k) in enumerate(cues,1):
        tx=special.get(i,wrap(q))
        assert tx.replace('\n',' ')==q, (i,q,tx)
        output.append(f'{i}\n{hh(a)} --> {hh(b)}\n{tx}\n')
        line=tx.replace('\n',' / ')
        trace.append(f'{i:3} {b-a:3.1f} {len(q)/(b-a):4.1f} {line}')
        if b-a<1 or b-a>5.5 or len(q)/(b-a)>22 or max(map(len,tx.splitlines()))>42:print('review',trace[-1])
    Path('../Quoridor-en.srt').write_text('\n'.join(output)+'\n')
    Path('caption-check.txt').write_text('\n'.join(trace))
    print(len(cues),'captions')
if __name__=='__main__':
    write_subs()
    print(make_meta())
