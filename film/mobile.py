import subprocess
from flags import optional_subtitles
from pathlib import Path
from assemble import probe
name='../Quoridor-720p.mp4'
def make():
    cmd=['ffmpeg','-hide_banner','-v','error','-y','-threads','2','-i','../Quoridor.mp4','-map','0:v:0','-map','0:a:0','-map','0:s:0','-map_chapters','0','-map_metadata','0','-vf','scale=1280:720:flags=lanczos+accurate_rnd,format=yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-preset','veryfast','-threads','3','-x264-params','keyint=90:min-keyint=24:scenecut=40:aq-mode=2:aq-strength=0.76:colorprim=bt709:transfer=bt709:colormatrix=bt709','-crf','21.5','-c:a','copy','-c:s','copy','-disposition:s:0','0','-movflags','+faststart',name]
    subprocess.run(cmd,check=True)
    optional_subtitles(name)
    d=probe(name);v,a,s=d['streams'][:3]
    assert int(v['nb_frames'])==17940 and v['width']==1280 and v['height']==720
    assert abs(float(v['duration'])-598)<.01 and s['disposition']['default']==0
    assert len(d['chapters'])==15
    print('Compact movie passed.',Path(name).stat().st_size/1e6,'MB',flush=True)
if __name__=='__main__':make()
