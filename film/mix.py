"""Original instrumental score, game Foley, and narration mix. Deterministic at 24 kHz."""
import math, wave, sys
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy import signal,ndimage
from timeline import timeline,SR,FPS
from edit import cut
import subprocess
tl=cut()
length=tl['credits'].offset+tl['credits'].length
N=round(length*SR)
rng=np.random.default_rng(5503)
def seconds(d):return np.arange(round(d*SR),dtype=np.float64)/SR
def readclip(path):
    with wave.open(str(path),'rb') as f:
        assert f.getframerate()==SR and f.getsampwidth()==2 and f.getnchannels()==1
        return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype('f')/32768
def output(path,x):
    with wave.open(str(path),'wb') as f:
        f.setframerate(SR);f.setsampwidth(2);f.setnchannels(2 if x.ndim==2 else 1)
        for i in range(0,len(x),SR*30): f.writeframes((np.clip(x[i:i+SR*30],-1,1)*32767.).round().astype('<i2').tobytes())
def voice_track():
    x=np.zeros(N,'f')
    hp=signal.butter(2,79,fs=SR,output='sos',btype='highpass')
    for s in tl.values():
        if not s.rows:continue
        clip=np.zeros(s.frames*(SR//FPS)+SR//3,'f')
        for r in s.rows:
            v=signal.sosfilt(hp,readclip(r['path'])).astype('f')
            a=round(r['at']*SR)
            rms=(v[:len(v)//600*600].reshape(-1,600)**2).mean(axis=1)
            g=.134/np.sqrt(rms[rms>.0001].mean())
            # Mild de-essing, mainly for very bright "s" and "sh" sounds.
            high=signal.sosfilt(signal.butter(2,5650,fs=SR,output='sos',btype='highpass'),v)
            brightness=np.sqrt(np.maximum(0.,ndimage.uniform_filter1d(high**2,540)))
            v-=high*np.minimum(.39,np.maximum(0.,brightness-.019)*6.8)
            # Gentle vocal riding, with no boost in silent gaps.
            riding=np.sqrt(np.maximum(0.,ndimage.uniform_filter1d(v**2,4400)))
            v*=np.clip((.083/(.0001+riding))**.25,.78,1.08)
            clip[a:a+len(v)]=g*v
        if s.warp!=1:
            raw=subprocess.run(['ffmpeg','-hide_banner','-v','error','-f','f32le','-ar',str(SR),'-ac','1','-i','pipe:0','-af','atempo='+str(1/s.warp),'-f','f32le','pipe:1'],input=clip.tobytes(),check=True,stdout=subprocess.PIPE).stdout
            clip=np.frombuffer(raw,'<f')
        i=s.first*(SR//FPS)
        L=s.count*(SR//FPS)
        assert np.max(np.abs(clip[L-384:L]))<.025,(s.key,'voice cut')
        x[i:i+L]=clip[:L]
    return x
def add(bus,time,wave1,vol=1,pan=0):
    a=round(time*SR); b=min(N,a+len(wave1))
    if b<=max(0,a):return
    y=wave1[max(0,-a):b-a]*vol
    view=bus[max(0,a):b]
    view[:,0]+=y*np.sqrt(1.-pan)
    view[:,1]+=y*np.sqrt(1.+pan)
def noise(t,freq,kind='lowpass',order=2):
    y=signal.sosfilt(signal.butter(order,freq,fs=SR,output='sos',btype=kind),rng.standard_normal(len(t)))
    return y/y.std()
def env(t,atk,fall,gate,tail=.19):
    return (1-np.exp(-t/atk))*np.exp(-t/fall-np.maximum(0,t-gate)/tail)
def release(x,ms=12):
    l=min(len(x),round(SR*ms*.001))
    x[-l:]*=np.cos(np.linspace(0,np.pi/2,l))**2
    return x.astype('f')
@lru_cache(maxsize=720)
def note(midi,kind,beats):
    freq=440*2**((midi-69)/12)
    gate=beats*.28
    t=seconds(gate+(.7 if kind not in ['pad','felt'] else 1.55))
    w=2*np.pi*freq*t
    sine=np.sin
    if kind=='felt':
        # A soft, slightly out-of-tune pair of tines above felted low notes.
        fm=.88*sine(2.003*w)*np.exp(-t*5.7)
        x=(.59*sine(w+fm)+.41*sine(1.0021*w+fm+.04)+.21*sine(2.002*w)*np.exp(-1.28*t)+.079*sine(3.017*w)*np.exp(-4.3*t))
        x+=noise(t,1390)*.021*np.exp(-56*t)
        x*=env(t,.011,1.9,gate,.27)
    elif kind=='pad':
        x=(.43*sine(w*.9983+.3)+.36*sine(w*1.0019+.1)+.26*sine(w+.9)+.156*sine(2.001*w+.83)+.066*sine(w*3.003))
        x*=env(t,.28,10.,gate,.41)
    elif kind=='bass':
        x=(sine(w+.25*np.exp(-69*t))+.37*sine(2*w+.2)*np.exp(-t*1.8)+.12*sine(w*3.002)*np.exp(-5*t))
        x*=env(t,.015,1.22,gate,.085)
    elif kind=='wood':
        x=(sine(w)+.37*sine(2.009*w+.06)*np.exp(-11*t)+.265*sine(4.015*w+.12)*np.exp(-21*t)+.08*sine(w*6.86)*np.exp(-51*t))
        x+=.046*noise(t,2400)*np.exp(-79*t)
        x*=env(t,.0032,.226,gate,.135)
    elif kind=='string':
        x=sine(w+.72*np.exp(-t*18)*sine(1.0013*w))+.28*sine(2.005*w)*np.exp(-7*t)+.12*sine(3.005*w)*np.exp(-11*t)+.14*sine(w*.994)
        x*=env(t,.005,.41,gate,.089)
    elif kind=='glass':
        x=(sine(w)+.26*sine(2.71*w)*np.exp(-7*t)+.15*sine(4.048*w)*np.exp(-14*t))*env(t,.0022,.58,gate,.21)
    else: raise KeyError(kind)
    return release(x)
@lru_cache(maxsize=36)
def drum(name,variant=0):
    t=seconds(.42)
    if name=='kick':
        x=np.sin(2*np.pi*(56*t+.93*(1-np.exp(-t*42))))*env(t,.0019,.079,.17,.04)
        x+=noise(t,620)*.068*env(t,.001,.012,.17)
    if name=='snare':
        x=noise(t,[530,3900],'bandpass')*.32*env(t,.007,.052,.09,.06)
        x+=(np.sin(2*np.pi*182*t)+.22*np.sin(2*np.pi*371*t))*.48*env(t,.004,.046,.16)
    if name=='hat':
        x=noise(t,[5200,9230],'bandpass')*.33*env(t,.005,.025+.003*variant,.063)
    if name in ['tap','thud','snap','down']:
        f={'tap':469,'thud':282,'snap':799,'down':352}[name]*(1+variant*.023)
        w=f*2*np.pi*t
        x=(np.sin(w)+.62*np.sin(w*1.814+.45)+.28*np.sin(w*3.25+.75))*env(t,.0009,.025,.25)
        x+=.83*noise(t,2920)*env(t,.0004,.007,.25)
        x+=.6*np.sin(w*.51+.22)*env(t,.001,.042,.25)
        if name=='thud': x+=noise(t,[779,3361],'bandpass')*.39*env(t,.00053,.024,.195)
        if name=='down':x+=noise(t,1500)*.41*env(t,.001,.038,.18)
    return release(x/np.max(abs(x)))
def air(d=.4):
    t=seconds(d);u=t/d
    return release(noise(t,[215,1280],'bandpass',3)*np.sin(np.pi*u)**3*.26)
def barseq(x,st,stop,nch,order,style,key,phase=0):
    # Durations follow the animation, with each phrase ending on a picture cut.
    steps=(stop-st)/(4*nch)
    seq=[[38,50,53,57,60,64,69],[34,50,53,57,60,65,69],[41,48,53,57,60,64,67],[36,48,52,55,62,64,67],[31,50,53,58,62,65,69],[33,48,52,57,60,64,67],[29,48,52,55,60,65,69],[36,50,53,55,58,62,67]]
    for i in range(nch):
        tm=st+i*steps*4
        chord=seq[int(order[i%len(order)])];r,a,b,c,d,e,f=[j+key for j in chord]
        def play(beat,m,k,dur=1,v=.4,pan=0,jitter=0):
            when=tm+steps*beat+(rng.random()-.5)*jitter
            add(x,when,note(m,k,max(1,round(dur*steps/.28))),v*rng.uniform(.91,1.07),pan)
        # Harmony, including a little space at phrase endings.
        padvol=[.19,.23,.19,.28,.18,.21][style]
        if i%4!=3 or style in (0,3,5):
            for ix,tone in enumerate([a,b,c,d]):
                play(0,tone,'pad',3.3,padvol*(1 if ix<3 else .69),[-.48,.36,-.19,.6][ix],.085)
        if i%4!=2 or style!=0:
            play(.02,r,'bass',2.45,.68 if style!=3 else .52)
        if (style in (1,2,4,5)) and i%4!=3:
            play(2.6 if i%2 else 2.,r+7 if i%2 else r+12,'bass',.76,.31)
        if style in (0,1,2,5):
            for j,h in enumerate([b,c,d,e][:3+(i%3==0)]):
                play(.059*j,h,'felt',2.6,.245 if j<3 else .17,(-.2,.23,.42,-.45)[j],.038)
        if style==3:
            for j,h in enumerate(([a,c,d,e] if i%3 else [a,b,c,e])[:3+i%2]):
                play(j*.52,h,'felt',2.,.32-j*.02,(-.34,.12,.43,-.45)[j],.047)
        if style in (1,2,4):
            # A quiet, swung pulse. Leave an occasional bar bare.
            if i%8 not in (7,):
                for beat in range(4):
                    add(x,tm+steps*beat,drum('kick' if beat%2==0 else 'snare'),.51 if not beat else (.31 if beat==2 else .21))
                    if style==2 and beat in (0,2):add(x,tm+steps*(beat+.55),drum('kick'),.21)
                    if i%4!=3:
                        add(x,tm+steps*(beat+.54)+.009,drum('hat',(i+beat)%3),.15 if beat%2 else .114,.42 if beat%2 else -.3)
                        if style==4:add(x,tm+steps*beat,drum('hat',(i+beat)%4),.072,-.23)
            if style==4:
                for j,h in enumerate([a,b,c,d]):
                    play(.11+j*.48,h,'string',1.2,.32,(-.2,.34,-.53,.39)[j])
                for j,h in enumerate([b,c,d]):
                    play(2.53+j*.025,h,'felt',1.01,.22,(-.32,.29,.12)[j])
        m=(i+phase)%8
        variants=[
            [(0.01,d),(.54,e),(1.54,c),(3.04,b)],
            [(.52,c),(1.51,b),(2.02,a)],
            [(.04,b),(1.03,d),(1.55,e),(2.56,c)],
            [(1.48,b),(2.52,c)],
            [(.53,c),(1.04,d),(2.52,a),(3.04,c)],
            [(0,e),(.51,d),(1.54,b)],
            [(.55,c),(2.03,d),(2.52,c),(3.03,b)],
            [(0.03,d),(1.03,c)]]
        for j,(bt,tone) in enumerate(variants[m]):
            if style==0 and m%2:continue
            if style==3 and m%4!=3:continue
            if style==4 and i%4==3:continue
            if style==5 and j>1:continue
            mode=['wood','string','wood','felt','wood','felt'][style]
            play(bt,tone+(12 if style in (0,3,5) else 0),mode,1.73 if style==5 else .84,[.23,.245,.22,.12,.22,.20][style]*(1 if j==0 else .86),(.26 if j%2 else -.21),.028)
        if i==nch-1 and style in (0,1,2,4):
            for j,h in enumerate([b,c,d]):play(2.58+.42*j,h,'wood',.42,.19,.22)
def compose():
    x=np.zeros((N,2),'f')
    def at(k):return tl[k].offset if isinstance(k,str) else k
    sections=[
        ('puzzle','title',5,'01047',0,0),
        ('title','rules',5,'21372',1,0),
        ('rules','scale',15,'21350273',1,0),
        ('scale','flood',12,'01054037',4,0),
        ('flood','back',11,'21305013',2,0),
        ('back','cut',11,'01234057',5,0),
        ('cut','storage',10,'04312513',1,0),
        ('storage','table',12,'01475043',4,0),
        ('table','reason',10,'21302413',2,0),
        ('reason','hidden',18,'51023413',5,2),
        ('hidden','distance',16,'02433127',2,2),
        ('distance','race',11,'01051047',3,2),
        ('race','corridor',16,'23040217',1,2),
        ('corridor','fence',9,'214720347',5,2),
        ('fence','votes',10,'51040273',1,0),
        ('votes','failures',17,'01354273',4,0),
        ('failures','trim',13,'04142750',3,0),
        ('trim',tl['trim'].picture(4.98),2,'47',5,0),
        (tl['trim'].picture(7.25),'reveal',4,'2132',0,0),
        ('reveal','exact',9,'05040137',3,0),
        ('exact','hard',12,'21352043',2,0),
        ('hard','draft',6,'010457',0,0),
        ('draft','open',7,'0105407',4,0),
        ('open','close',11,'41053013742',3,0),
        ('close','credits',6,'015427',5,0)]
    for phase,(first,last,count,order,mode,key) in enumerate(sections):
        barseq(x,at(first),at(last),count,order,mode,key,phase)
    # A short closing phrase, resolved on the final credits.
    end=tl['credits'].offset
    for t0,tones in [(0,[34,53,57,62,65]),(1.22,[36,52,55,60,67]),(2.47,[41,48,53,57,60,64])]:
        for j,q in enumerate(tones):
            add(x,end+t0+.028*j,note(q,'felt' if j else 'bass',11 if t0>2 else 4),.45 if j else .75,(-1)**j*.24)
    for j,(t0,tone) in enumerate([(0,62),(.31,65),(.93,69),(1.25,67),(1.86,64),(2.45,65),(3.09,69),(3.40,72),(4.02,65)]):
        add(x,end+t0,note(tone,'wood',6),.54,(-1)**j*.22)
    # Diffuse, short stereo room, plus a subtle slap on opposite sides.
    for i,(d,g) in enumerate([(.041,.125),(.083,.103),(.131,.091),(.207,.063),(.317,.039)]):
        n=round(d*SR)
        x[n:,i%2]+=x[:-n,1-i%2]*g
    for i in range(2):
        x[:,i]=signal.sosfilt(signal.butter(2,48,fs=SR,output='sos',btype='highpass'),x[:,i])
    # Even out bars on a slow contour. Let the music rise briefly at chapters.
    hop=800
    powers=np.mean(x.reshape(-1,hop,2)**2,axis=(1,2))
    t=np.arange(len(powers))/30
    rms=np.sqrt(ndimage.gaussian_filter1d(powers,35))
    v=.0136/np.clip(rms,.26,.95)**.86
    for k in ('title','back','table','reason','distance','fence','trim','exact','open'):
        v*=1+.43*np.exp(-((t-at(k)+.04)/.86)**2)
    for k,d in [('puzzle',7.4),('failures',5.9),('trim',6.32),('hard',12.15),('close',11.4)]:
        v*=1-.66*np.exp(-((t-at(k)-d)/1.07)**2)
    v*=1+2.55*np.clip((t-end+.55)/1.15,0,1)
    v*=np.clip((length-.29-t)/1.65,0,1)**1.56
    v*=np.clip(t/.38,0,1)
    for i in range(0,len(powers),600):
        l=i*hop;r=min(N,(i+600)*hop)
        x[l:r]*=np.interp(np.arange(l,r)/SR,t,v).astype('f')[:,None]
    return x
def effects():
    x=np.zeros((N,2),'f')
    def at(k,tm):
        return tl[k].picture(tm if not isinstance(tm,tuple) else tl[k].w(tm[0],tm[1])+tm[2])
    def tap(k,tm,mode='tap',level=.126,side=.14,ver=0):
        t=at(k,tm)
        add(x,t,drum(mode,ver),level,side)
        add(x,t+.036,drum(mode,ver),level*.105,-side)
        add(x,t+.066,drum(mode,ver),level*.042,side)
        if mode=='thud':add(x,t+.057,drum('down',2),level*.26,side)
    def ring(k,tm,pitch=72,v=.034,pan=.03):
        t=at(k,tm)
        add(x,t,note(pitch,'glass',3),v,pan)
        add(x,t+.075,note(pitch+7,'wood',3),v*.51,-.24)
    def swoosh(k,tm,d=.36,v=.035):
        add(x,at(k,tm)-d*.67,air(d),v,.3)
    for k in ('title','scale','back','table','reason','distance','fence','check','exact','open'):
        swoosh(k,0,.49,.032)
    tap('puzzle',.4,'down',.18)
    tap('puzzle',(1,'step',.05))
    tap('puzzle',(1,'wall',.03),'thud',.18)
    ring('puzzle',(2,'wins',.04),69,.024)
    ring('title',.31,72,.032)
    for i in range(6):tap('title',tl['title'].w(2,'filled')+.12+i*.069,'snap',.054,.06,i)
    tap('rules',(1,'take',.51))
    tap('rules',(1,'wall',-.035),'thud',.174)
    for k,tm in [('jump',(0,'jump',.39)),('jump',(2,'actually',.16)),('distance',(2,'sideways',.59)),('shuttle',(1,'jump',.2)),('reveal',5.81)]:
        t=(at(k,tm)-tl[k].offset)/tl[k].warp
        swoosh(k,t-.15,.42,.055)
        tap(k,t,'down',.157,.19)
    tap('jump',3.31,'thud',.155)
    for i in range(7):tap('proof',6.9+i*.128,'snap',.038,.16,i)
    for j in range(8):tap('frontier',3.04+j*.48,'snap',.041,.19,j)
    for i in range(2):swoosh('flood',2.45+i*3.77,.72,.034)
    swoosh('mirror',2.02,.37,.036)
    tap('back',1.18,'thud',.133)
    tap('back',1.91,'thud',.142)
    ring('cut',9.95,69,.022)
    for i in range(5):tap('storage',2.66+i*.28,'tap',.065,.16,i)
    swoosh('pack',5.21)
    for i in range(6):tap('table',4.72+i*.102,'snap',.072,(i-2.5)*.136,i)
    ring('table',5.47,72,.032)
    for i in range(4):tap('six',2.38+i*.83,'tap',.072,(-1)**i*.19,i)
    tap('lists',(0,'must',.32),'thud',.166)
    for x1 in ('too','doors'):tap('reuse',(1,x1,.22),'thud',.129)
    for tm in (1.93,3.18,4.42):
        tap('swap',tm,'thud' if tm!=3.18 else 'down',.116,-.4)
        tap('swap',tm+.035,'thud' if tm!=3.18 else 'down',.116,.4,3)
    swoosh('swap',(2,'slide',.33),.62,.041)
    tap('swap',(2,'blocks',.09),'snap',.084)
    ring('contact',12.23,74,.019)
    for i,(r,q,d) in enumerate([(1,'steps',.34),(2,'two',.04),(2,'ordinary',.48)]):tap('shuttle',(r,q,d),'tap',.126,.2,i)
    tap('reserve',(0,'placing',.09),'thud')
    for i in range(5):tap('corridor',10.18+i*.534,'down' if i%2 else 'tap',.084,.2,2*(i%2))
    for j in range(8):tap('bits',4.52+j*.104,'snap',.038,.08,j)
    for j in range(2):tap('proxy',3.015+1.03*j,'thud',.098,.23,j)
    tap('proxy',6.6,'tap',.13)
    for j in range(3):tap('numbers',.87+j*.24,'snap',.049,(j-1)*.33,j)
    for j in range(4):tap('horizon',2.0+j*.77,'down',.086,.16,2*(j%2))
    tap('horizon',5.04,'snap',.081)
    swoosh('horizon',9.82,.76,.023)
    tap('fence',(1,'horizontal',.16),'thud',.168)
    swoosh('fence',7.29,.53,.044)
    tap('fence',(2,'build',.38),'thud',.176)
    tap('tactics',(0,'preventing',.22),'thud',.106,-.25)
    tap('tactics',(1,'setups',.026),'thud',.109,.12)
    tap('tactics',(2,'stepped',.34),'tap',.107,.4)
    for i in range(2):tap('votes',2.05+2.17*i,'thud',.127,(-1)**(1+i)*.3)
    for i in range(3):swoosh('trials',[4.68,6.32,7.84][i],.44,.023)
    tap('chain',3.19,'thud',.185)
    for i in range(10):tap('check',2.8+.364*i,'snap',.033,.22,6-i)
    swoosh('check',11.92)
    swoosh('trim',5.13,.53,.056)
    tap('trim',7.72,'thud',.214)
    for i in range(2):tap('trim',9.07+i*.53,'snap',.089,.21,2-i)
    ring('trim',15.21,69,.029)
    tap('reveal',.78,'tap',.15)
    for i in range(8):
        tc0=6.8+(.73+i)*.615
        tap('reveal' if i<4 else 'loop',tc0 if i<4 else tc0-tl['reveal'].dur,'tap' if i%2 else 'down',.094,.13,(i%4)*2)
    ring('loop',11.99,69,.021)
    for j in range(42):
        tm=.25+(j+.73)*12.44/42
        tap('exact',tm,'tap' if j%2 else 'down',.056 if j!=41 else .126,-.23,2*(j%3))
    ring('exact',12.67,72,.035)
    for j in range(11):tap('late',1.11+(j+.82)*3.03/11,'thud' if j==10 else 'down',.074,.12,j%4)
    swoosh('late',6.86,.68,.041)
    tap('hard',5.71,'tap',.179)
    tap('hard',10.43,'thud',.173)
    for j in range(3):tap('draft',11.99+.39*j,'tap',.092,-.3,1-j)
    tap('close',11.11,'tap',.212)
    return x
def main():
    v=voice_track()
    print('Voice RMS, peak',np.sqrt(np.mean(v**2)),np.abs(v).max(),flush=True)
    m=compose()
    print('Score RMS, peak',np.sqrt(np.mean(m[:-SR*8]**2)),np.abs(m).max(),flush=True)
    fx=effects()
    print('Foley RMS, peak',np.sqrt(np.mean(fx**2)),np.abs(fx).max(),flush=True)
    # A little room for the narration while keeping the score full in the pauses.
    bins=np.sqrt(np.mean(v.reshape(-1,240)**2,axis=1))
    venv=ndimage.gaussian_filter1d(np.clip(bins/.073,0,1),10)
    m*=np.repeat(1.13-.20*venv,240)[:,None]
    m+=fx
    del fx
    m+=v[:,None]
    m*=1.005
    # Linked peak limiter with a short lookahead, no change to stereo image.
    pk=np.max(np.abs(m).reshape(-1,48*2),axis=1)
    g=ndimage.gaussian_filter1d(np.minimum(1,.765/np.maximum(.001,ndimage.maximum_filter1d(pk,15))),2.1)
    m*=np.repeat(g,48)[:,None]
    print('Master RMS, peak',np.sqrt(np.mean(m**2)),np.abs(m).max(),flush=True)
    output('master.wav',m)
if __name__=='__main__':main()
