"""Non-destructive final playback and timing checks."""
from pathlib import Path
import numpy as np,subprocess,wave
from scipy import signal
from edit import cut
tl=cut()
file='../Quoridor.mp4'
def extract(indices):
    frame_list=[]
    for k,p in indices:
        s=tl[k]
        seek=s.offset+p*s.length
        frame_list.append(str(round(seek*30)))
    vf="select='"+'+'.join('eq(n,'+m+')' for m in frame_list)+"',scale=450:-2:flags=lanczos,tile=3x4"
    subprocess.run(['ffmpeg','-v','error','-y','-threads','2','-i',file,'-an','-sn','-vf',vf,'-frames:v','1','preview/finished.png'],check=True)
def sync():
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',file,'-map','0:a:0','-ar','24000','-ac','1','-f','f32le','pipe:1'])
    x=np.frombuffer(raw,'<f')
    with wave.open('master.wav','rb') as f:
        y=(np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2).mean(axis=1)/32768.).astype('f')
    assert abs(len(x)-len(y))<1024
    delays=[];corr=[]
    for s in tl.values():
        pos=round(24000*(s.offset+s.length*.37))
        xa=x[pos-7200:pos+26400];yb=y[pos:pos+19200]
        lag=signal.correlate(xa,yb,'valid',method='fft')
        delays.append(int(np.argmax(lag))-7200)
        corr.append(np.corrcoef(x[pos:pos+19200],yb)[0,1])
    print('Compared all',len(tl),'shots against the final mix. Worst audio offset',max(map(abs,delays))/24,'ms, lowest correlation',min(corr),flush=True)
    assert max(map(abs,delays))<24
    assert min(corr)>.992
if __name__=='__main__':
    sync()
    extract([('puzzle',.7),('frontier',.89),('table',.94),('bits',.92),('hidden',.9),('distance',.96),('fence',.46),('chain',.96),('trim',.95),('exact',.98),('draft',.665),('credits',.62)])
