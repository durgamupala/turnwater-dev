"""Spoken lines, from raw takes to what the game loads.
   bram_voice.py TAKES_DIR GAME_DIR   (TAKES_DIR: <line>_<take>.wav, made with Chatterbox and voices/bram.wav; lines.json: {line: text})
   WHO=pia (or tove) in the environment, with REF=that voice, does the same for somebody else.
   Picks the take whose words are right and whose voice is nearest to the approved one, trims it, levels it, writes public/audio/voice/bram_<line>.mp3
   and src/foot/bramlines.ts (words, length, and how far the mouth is open 30 times a second)."""
import sys,json,re,glob,subprocess,os,numpy as np,librosa,soundfile as sf
from faster_whisper import WhisperModel
from chatterbox.models.voice_encoder import VoiceEncoder
from safetensors.torch import load_file
T,G=sys.argv[1:3];WHO=os.environ.get('WHO','bram');L=json.load(open(T+'/lines.json'));M=os.environ.get('MODEL','/tmp/vox/m');REF=os.environ.get('REF','/tmp/vox/bram.wav')
w=WhisperModel('base.en',device='cpu',compute_type='int8');ve=VoiceEncoder();ve.load_state_dict(load_file(M+'/ve.safetensors'));ve.eval()
emb=lambda x:ve.embeds_from_wavs([x],sample_rate=16000).mean(0)
ref=emb(librosa.load(REF,sr=16000)[0]);norm=lambda s:re.sub(r'[^a-z ]','',s.lower().replace("4 o'clock","four oclock").replace("30","thirty")).split()
os.makedirs(G+'/public/audio/voice',exist_ok=True);out={}
import difflib
for k,t in L.items():
    best=None
    for f in sorted(glob.glob(f'{T}/{k}_*.wav')):
        x,_=librosa.load(f,sr=16000);said=' '.join(s.text for s in w.transcribe(x)[0]);ok=difflib.SequenceMatcher(None,norm(said),norm(t)).ratio();e=emb(x);sim=float(e@ref/np.linalg.norm(e)/np.linalg.norm(ref))
        print(k,os.path.basename(f),round(ok,2),round(sim,3),said,flush=True)
        if best is None or (ok*2+sim)>best[0]:best=(ok*2+sim,f)
    x,sr=librosa.load(best[1],sr=24000);_,(a,b)=librosa.effects.trim(x,top_db=36);x=x[max(0,a-1400):b+2400].copy();n=480;x[:n]*=np.linspace(0,1,n);x[-2400:]*=np.linspace(1,0,2400)
    r=np.sqrt(np.mean(x[np.abs(x)>.02*np.abs(x).max()]**2));x=np.tanh(x*(.13/r)/.9)*.9;sf.write('/tmp/_v.wav',x,sr);subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/_v.wav','-ac','1','-b:a','64k',f'{G}/public/audio/voice/{WHO}_{k}.mp3'],check=True)
    # the mouth: loudness of the voiced part (200 to 3000 Hz), a hiss keeps it nearly shut
    S=np.abs(librosa.stft(x,n_fft=1024,hop_length=sr//30,center=True));fr=librosa.fft_frequencies(sr=sr,n_fft=1024);v=np.sqrt((S[(fr>200)&(fr<3000)]**2).sum(0));h=np.sqrt((S[fr>4000]**2).sum(0));v=v/np.percentile(v,95);v=np.clip((v-.08)/.92,0,1)**.65*np.clip(1.3-h/(np.percentile(h,97)+1e-6)*.7*(h>v*S.max()*0),.35,1)
    out[k]=dict(say=t,d=round(len(x)/sr,2),env=''.join(str(int(round(min(1,q)*9))) for q in v))
s="/* Made by lab/footwalk/bram_voice.py: "+WHO.capitalize()+"'s lines, their length in seconds, and how far the mouth is open (0 to 9), 30 times a second.\n   The voice is made by a machine (Chatterbox, MIT licence); it is nobody's. */\nexport const SAID = {\n"+''.join(f"  {k}: {{ say: {json.dumps(v['say'].replace(chr(39),chr(0x2019)))}, d: {v['d']}, env: '{v['env']}' }},\n" for k,v in out.items())+"};\nexport type Line = keyof typeof SAID;\n"
open(G+f'/src/foot/{WHO}lines.ts','w').write(s)
