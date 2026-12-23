"""Mux the rendered shots, captions and original sound. Audit the streams and chapters."""
import json,subprocess,re,sys,wave,struct
from flags import optional_subtitles
from captions import tl,make_meta,make_cues,write_subs,CHAPTERS
from pathlib import Path
FPS=30
out='../Quoridor.mp4'
def run(command,**kw):
    return subprocess.run(command,check=True,**kw)
def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-show_chapters','-of','json',str(path)]))
def shot_check(partial=False):
    found=0
    for k,s in tl.items():
        name=Path(f'final/{s.index:02d}-{k}.mp4')
        if not name.exists() and partial:continue
        if partial and b'moov' not in name.read_bytes()[-200000:]:continue
        v=probe(name)['streams'][0]
        assert int(v['nb_frames'])==s.count,(k,v['nb_frames'],s.count)
        assert v['width']==1920 and v['height']==1080 and v['pix_fmt']=='yuv420p'
        assert v['r_frame_rate']=='30/1' and v['color_space']=='bt709' and v['codec_name']=='h264'
        found+=s.count
    print('Verified',found,'video frames in the rendered shots.',flush=True)
def mux():
    shot_check()
    with wave.open('master.wav','rb') as f:
        assert f.getframerate()==24000 and f.getnframes()==24000*598 and f.getnchannels()==2
    write_subs()
    make_meta()
    args=['ffmpeg','-hide_banner','-v','warning','-y','-f','concat','-safe','0','-i','parts.txt',
          '-i','master.wav','-i','../Quoridor-en.srt','-f','ffmetadata','-i','chapters.ffmeta',
          '-map','0:v:0','-map','1:a:0','-map','2:s:0','-map_chapters','3','-map_metadata','3',
          '-c:v','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','90000','-c:a','aac','-b:a','192k','-ar','48000',
          '-c:s','mov_text','-metadata:s:s:0','language=eng','-metadata:s:s:0','handler_name=English',
          '-metadata:s:a:0','language=eng','-metadata:s:a:0','handler_name=Narration and original score',
          '-metadata:s:v:0','handler_name=The Race to Solve Quoridor','-disposition:s:0','0','-movflags','+faststart',out]
    run(args)
    optional_subtitles(out)
def verify(decode=False):
    d=probe(out)
    v,a,sub=d['streams'][:3]
    assert v['codec_name']=='h264' and v['pix_fmt']=='yuv420p' and v['width']==1920 and v['height']==1080
    assert v['color_primaries']==v['color_transfer']==v['color_space']=='bt709'
    assert sub['disposition']['default']==0
    assert a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000'
    assert sub['codec_name']=='mov_text' and sub['tags']['language']=='eng'
    assert v['r_frame_rate']=='30/1' and int(v['nb_frames'])==17940
    assert all(abs(float(w['duration'])-598)<.04 for w in [d['format'],v,a])
    assert len(d['chapters'])==len(CHAPTERS)
    for k,ch in zip(CHAPTERS,d['chapters']):
        assert ch['tags']['title']==CHAPTERS[k] and abs(float(ch['start_time'])-tl[k].offset)<.003
    boxes=[]
    with open(out,'rb') as f:
        while f.tell()<Path(out).stat().st_size:
            n,kind=struct.unpack('>I4s',f.read(8))
            boxes.append(kind)
            assert n>0
            f.seek(n-8,1)
    assert boxes.index(b'moov')<boxes.index(b'mdat')
    # Confirm that concatenation introduced no time gaps, duplicate frames or drift.
    data=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts_time','-of','csv=p=0',out]).decode()
    pts=sorted(float(x.split(',')[0]) for x in data.splitlines() if x.strip())
    assert len(pts)==17940
    delta=max(abs(p-j/FPS) for j,p in enumerate(pts))
    assert delta<.001,delta
    subtitle=subprocess.check_output(['ffmpeg','-v','error','-i',out,'-map','0:s:0','-f','srt','pipe:1']).decode()
    clean=lambda t: re.sub(r'\s+',' ',t.strip())
    def txt(s):return [clean(' '.join(t.strip().splitlines()[2:])) for t in s.strip().split('\n\n')]
    assert txt(subtitle)==txt(Path('../Quoridor-en.srt').read_text())
    print('Media verified',float(d['format']['size'])/1e6,'MB,',len(pts),'frames,',len(d['chapters']),'chapters,',len(txt(subtitle)),'captions. Max PTS error',delta,flush=True)
    if decode:
        run(['ffmpeg','-xerror','-hide_banner','-nostats','-v','error','-threads','3','-i',out,'-map','0:v:0','-map','0:a:0','-f','null','-'])
        print('Full audiovisual decode passed.')
if __name__=='__main__':
    if 'partial' in sys.argv:shot_check(True)
    else:
        if 'verify' not in sys.argv:mux()
        verify('decode' in sys.argv)
