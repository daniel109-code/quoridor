"""One speech-synchronous editing timeline shared by the animation, score and subtitles."""
import json,re,math,csv
from pathlib import Path
FPS=30
SR=24000
SCENE_ORDER=[x.strip().splitlines()[0] for x in Path('story.txt').read_text().split('@ ') if x.strip()]
CHAPTERS={'puzzle':'Which move wins?', 'rules':'How to play and what a proof needs','scale':'Where 44,000 years came from','flood':'What Grant Slatton already knew','back':'Solving games backwards','storage':'Fitting trillions of positions on disk','table':'The six missing results','reason':'One proof for many boards','distance':'Why the shorter path can lose','fence':'A wall that blocks a wall','check':'Checking every required reply','trim':'The answer to the opening puzzle','exact':'What changes with a fifth wall','draft':'Where the proof stopped','horizon':'How long could a win take?'}
ACCENTS={'puzzle':{1:.40,2:.37,3:.49},'title':{0:.42},'proof':{0:.32},'scale':{0:.35},'distance':{1:.39},'fence':{1:.31,2:.28},'trim':{0:.32,1:.63},'reveal':{0:.34,1:.34,2:.65},'late':{1:.34},'hard':{1:.34,2:.29},'open':{0:.31},'close':{0:.46,1:.49,2:1.04}}
def combine_words(r,ph):
    a=r['text'].split()
    if len(a)==len(r['words']):return r['words']
    # Unstressed function words are sometimes joined in the phoneme stream.
    fused=['of the','for the','from the','in the','out of','at a','for a','of a','to a','to the','and the','in a','was a','is a']
    pp=ph.split()
    assert len(pp)==len(r['words'])
    w=[]
    for token,pair in zip(pp,r['words']):
        i=len(w)
        phrase=' '.join(a[i:i+2]).lower().strip('.,?!')
        if token=='wʊdhˌævtə':
            mid1=pair[0]+(pair[1]-pair[0])*.37;mid2=pair[0]+(pair[1]-pair[0])*.74
            w.extend([[pair[0],mid1],[mid1,mid2],[mid2,pair[1]]]);continue
        if token in ['ðˈɪswˌʌn.', 'ətwˈʌns,', 'ɪnðə', 'kˌʊdəv'] or len(a)-i>len(pp)-(len(w)) and phrase in fused and token in ['ʌvðə','fəɹðə','fɹʌmðə','ɪnðə','ˌaʊɾəv','æɾə','fəɹə','ʌvə','təɹə','təðə','ændðə','ɪnə','wəzə','ɪzə','tuːðə','təɐ','təə','fɔːɹə','ɪnðə,','ˌɪnðə','əndðə','ɪnðɪ','ʌvðɪ','fəɹðiː','frʌmðə']:
            mid=int((pair[0]+pair[1])*.5)
            w.extend([[pair[0],mid],[mid,pair[1]]])
        else:w.append(pair)
    if len(w)!=len(a):
        print('UNMATCHED',r['text'],pp)
        raise ValueError(r['text'])
    return w
class Scene:
    def __init__(self,key,index,fstart):
        self.key=key;self.index=index;self.fstart=fstart;self.start=fstart/FPS
        self.t=0
        if key=='credits':
            self.frames=198;self.dur=self.frames/FPS;self.rows=[];self.ts=[];return
        self.rows=json.load(open(f'voices/{key}.json'))
        self.ts=[]
        t=.19 if key in CHAPTERS else .135
        if not index:t=.35
        for i,row in enumerate(self.rows):
            row['at']=round(t*SR)/SR
            row['end']=row['at']+row['dt']
            self.ts.append(row['at'])
            t=row['end']+ACCENTS.get(key,{}).get(i,.185 if i!=len(self.rows)-1 else (.3 if key in CHAPTERS else .217))
        self.frames=round(t*FPS)+{"late":36,"hard":12,"draft":9,"open":12}.get(key,0)
        self.dur=self.frames/FPS
        self.ts.append(self.dur)
    def align(self,words):
        for r,q in zip(self.rows,words):
            assert q['text']==r['text'],(q['text'],r['text'])
            parts=combine_words(q,r['phonemes'])
            leading=min(.11,max(.015,(r['dt']-q['ticks'][1]*.025)*.37))
            wbase=parts[0][0];wend=parts[-1][1]
            scale=(r['dt']-leading-.045)/max(1,wend-wbase)
            r['words']=[[r['at']+leading+scale*(v-wbase) for v in pair] for pair in parts]
    def time(self,sec):
        self.t=float(sec);self.p=self.t/self.dur
        return self
    def w(self,i=0,tok=None):
        if tok is None:return self.ts[i]
        r=self.rows[i]
        if isinstance(tok,int):return r['words'][tok][0]
        if isinstance(tok,float):return r['at']+r['dt']*tok
        if isinstance(tok,str):
            idx=r['text'].lower().index(tok.lower())
            n=len(r['text'][:idx].strip().split())
            return r['words'][n][0]
        raise TypeError(tok)
    def end(self,i):return self.rows[i]['end']
    def r(self,i=0,token=None):return self.t-self.w(i,token)
    def u(self,i=0,tok=None,delay=0,d=.53):
        v=(self.r(i,tok)-delay)/d
        return max(0.,min(v,1.))
    def a(self,i=0,tok=None,delay=0,d=.53):
        x=self.u(i,tok,delay,d)
        return x*x*(3-2*x)
    def progress(self,i=0,start=None,stop=None):
        t=self.w(i,start)
        b=self.end(i) if stop is None else self.w(i,stop)
        return min(1.,max(0.,(self.t-t)/max(.02,b-t)))
    def stage(self):
        return max(0,sum(self.t>=x for x in self.ts)-1)
def timeline():
    d={}
    tm=0
    words=json.load(open('align.json')) if Path('align.json').exists() else {}
    if Path('align-pack.json').exists():words['pack']=json.load(open('align-pack.json'))
    for i,k in enumerate(SCENE_ORDER+['credits']):
        sc=Scene(k,i,tm)
        if k in words:sc.align(words[k])
        else:
            for r in sc.rows:
                n=len(r['text'])
                r['words']=[(r['at']+x.start()/n*r['dt'],r['at']+x.end()/n*r['dt'])for x in re.finditer(r'\S+',r['text'])]
        tm+=sc.frames
        d[k]=sc
    return d
def stamp(t):
    s=round(t)
    return '%02d:%02d'%(s//60,s%60)
if __name__=='__main__':
    tl=timeline()
    print('Duration',tl['credits'].start+tl['credits'].dur)
    for k,s in tl.items():
        print(f'{s.index:2} {k:11} {stamp(s.start):>5}  {s.dur:6.2f} |',' '.join('%5.2f'%v for v in s.ts[:-1]))
