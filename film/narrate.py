from speech import *
from scipy.signal import butter,sosfilt
import sys
VERSION='B'
V={'af_heart':.64,'af_bella':.36}
def story():
    return {s.strip().splitlines()[0]:s.strip().splitlines()[1:] for s in Path('story.txt').read_text().split('@ ') if s.strip()}
def strip(x):
    # Find the edges of the voice and keep consonant tails.
    block=120
    rms=np.sqrt((x[:len(x)//block*block].reshape(-1,block)**2).mean(axis=1))
    refs=np.flatnonzero(rms>0.00155)
    a=max(0,(refs[0]-12)*block)
    b=min(len(x),(refs[-1]+16)*block)
    x=x[a:b].copy()
    for part in [x[:450],x[-550:][::-1]]:
        part*=np.linspace(0,1,len(part))**2
    return x
def trans(s):
    s=s.replace('Quoridor','Corridor').replace('Corridor.','Corridor.').replace("won't","will not")
    ps=ipa(s)
    ps=ps.replace("kˈɔːɹɪdˌɔːɹ","kˈɔɹədˌɔɹ").replace("kˈɔːɹɪdəɹ","kˈɔɹədˌɔɹ")
    return ps
def speak(line,tempo=1.0,variant=''):
    p=trans(line)
    key=hashlib.sha256((str(V)+p+str(tempo)+VERSION+variant).encode()).hexdigest()[:16]
    path=wavdir/(key+'.wav')
    if not path.exists():
        a=run(p,V,tempo)
        if np.max(np.abs(a))>.97:a*=.97/np.max(np.abs(a))
        write(path,strip(a))
    return read(path),str(path),p
def main():
    all=story()
    sel=sys.argv[1:]
    total=0;words=0;count=0
    for part,lines in all.items():
        if sel and part not in sel:continue
        cues=[];rt=0;w=0
        for i,s in enumerate(lines):
            speed=1.
            x,path,p=speak(s,speed)
            info=dict(text=s,phonemes=p,path=path,dt=len(x)/RATE)
            cues.append(info)
            rt+=len(x)/RATE;w+=len(s.split());count+=1
        total+=rt;words+=w
        Path(f'voices/{part}.json').write_text(json.dumps(cues,ensure_ascii=False,indent=2))
        print(f'{part:12s} {rt:4.2f}s {w:2d} words {w/rt*60:3.0f}wpm, total {total:.1f} ({total+count*.18:.1f} with breaks) at {words/total*60:.1f} wpm',flush=True)
if __name__=='__main__':main()
