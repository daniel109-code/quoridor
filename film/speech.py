"""Generate and cache local English narration with Kokoro-82M."""
import ctypes as ct
from pathlib import Path
import numpy as np, json, os, re, wave, hashlib, time
import espeakng_loader
base=Path('assets')
wavdir=Path('voices')
RATE=24000
vocab=json.loads((base/'tokenizer.json').read_text())['model']['vocab']
sp=ct.CDLL(espeakng_loader.get_library_path())
sp.espeak_Initialize.argtypes=(ct.c_int,ct.c_int,ct.c_char_p,ct.c_int)
sp.espeak_Initialize.restype=ct.c_int
sp.espeak_SetVoiceByName.argtypes=(ct.c_char_p,)
sp.espeak_SetVoiceByName.restype=ct.c_int
sp.espeak_TextToPhonemes.argtypes=(ct.POINTER(ct.c_char_p),ct.c_int,ct.c_int)
sp.espeak_TextToPhonemes.restype=ct.c_char_p
assert sp.espeak_Initialize(2,0,str(espeakng_loader.get_data_path()).encode(),0)>0
assert sp.espeak_SetVoiceByName(b'en-us')==0
def ipa(text):
    chunks=[]
    for part in re.split(r"([,.?!…—])",text):
        if not part.strip():continue
        if part in ',.?!…—':
            if chunks:chunks[-1]+=part
            continue
        tx=ct.c_char_p(part.strip().encode('utf-8'))
        while tx.value:
            ret=sp.espeak_TextToPhonemes(ct.byref(tx),1,2).decode().strip()
            if ret:chunks.append(ret)
    ph=' '.join(chunks)
    for old,new in (('tʃ','ʧ'),('dʒ','ʤ'),('ɬ','l'),('ɝ','ɜɹ'),('ɚ','əɹ'),('r','ɹ'),('ɐ','ə'),('ɫ','l'),('əʊ','oʊ'),('ɹ̩','əɹ'),('ʔ','t'),('̩',''),('‍',''),('\u200d',''),('̯','')):
        ph=ph.replace(old,new)
    ph=ph.replace('ɹɹ','ɹ')
    if set(ph)-set(vocab):print('other symbols',set(ph)-set(vocab))
    return ph
def model():
    import onnxruntime as rt
    rt.disable_telemetry_events()
    so=rt.SessionOptions()
    so.intra_op_num_threads=3
    so.inter_op_num_threads=1
    so.log_severity_level=3
    return rt.InferenceSession(str(base/'kokoro.onnx'),so,providers=['CPUExecutionProvider'])
def write(path,audio,rate=RATE):
    with wave.open(str(path),'wb') as f:
        f.setnchannels(1 if audio.ndim==1 else audio.shape[1])
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes((np.clip(audio,-1.,1.)*32767.).round().astype('<i2').tobytes())
def read(path):
    with wave.open(str(path),'rb') as f:
        return np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype('f')/32768
_session=None
profiles={}
def run(ph,voices='af_heart',tempo=1.0):
    global _session
    if _session is None:_session=model()
    seq=[vocab[i] for i in ph if i in vocab]
    assert len(seq)<510
    if isinstance(voices,str):voices={voices:1.0}
    style=np.zeros((1,256),'f')
    for v,w in voices.items():
        if v not in profiles:profiles[v]=np.fromfile(base/(v+'.bin'),dtype='f').reshape(-1,1,256)
        style+=w*profiles[v][len(seq)-1]
    audio=_session.run(None,{'input_ids':np.array([[0]+seq+[0]],np.int64),'style':style,'speed':np.array([tempo],np.float32)})[0].reshape(-1)
    return audio
if __name__=='__main__':
    for t in ["Quoridor. Grant Slatton solved it. Did he?", "Pick a move for Orange. One step forward, or a wall behind you?", "Green has seventy three replies. Exactly one saves the game.", "Pawns pass through these squares. A three step lead.", "I'll jump sideways, then move to D five.", "A seven by seven board. Six trillion positions."]:
        print(t,'\n',ipa(t),flush=True)
    ph=ipa("Pick a move for Orange. One step forward, or a wall behind you?")
    for i,v in enumerate(['af_heart',{'af_heart':.64,'af_bella':.36},{'am_michael':.72,'am_fenrir':.28},'am_echo']):
        a=run(ph,v,.98)
        print(i, v, len(a)/RATE, np.abs(a).max(),flush=True)
        write(f'preview/voice{i}.wav',a)
