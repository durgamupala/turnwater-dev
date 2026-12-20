import subprocess, glob, os, numpy as np, soundfile as sf
OUT='/home/user/turnwater-dev/game/public/audio'
for d in ('music','amb','sfx'): os.makedirs(f'{OUT}/{d}',exist_ok=True)
def trim(x,sr,db=-62):
    a=np.abs(x).max(1) if x.ndim>1 else np.abs(x); th=10**(db/20)*a.max(); idx=np.where(a>th)[0]
    e=min(len(x),idx[-1]+int(.03*sr)); y=x[:e].copy(); n=min(int(.02*sr),len(y)); y[-n:]*=np.linspace(1,0,n)[:,None] if y.ndim>1 else np.linspace(1,0,n); return y
def enc(src,dst,br,mono=False,trimit=False,gain_db=0):
    x,sr=sf.read(src,always_2d=True)
    if trimit: x=trim(x,sr)
    if mono: x=x.mean(1,keepdims=True)
    x=x*10**(gain_db/20); tmp='/tmp/enc/t.wav'; sf.write(tmp,x,sr,subtype='PCM_16')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',tmp,'-ar','44100','-c:a','libmp3lame','-b:a',br,dst],check=True)
enc('/tmp/mus/theme.wav',f'{OUT}/music/theme.mp3','112k')
enc('/tmp/mus/menu.wav',f'{OUT}/music/valley.mp3','96k')
for f in glob.glob('/tmp/snd/out/amb/*.wav'):
    enc(f,f'{OUT}/amb/'+os.path.basename(f)[:-4]+'.mp3','80k')
for f in glob.glob('/tmp/snd/out/sfx/*.wav'):
    n=os.path.basename(f)[:-4]; st=n.startswith('fs_') or n.startswith('flint') or n in('splash',)
    enc(f,f'{OUT}/sfx/{n}.mp3','64k' if st else '96k',mono=st)
for f in glob.glob('/tmp/snd/own/*.wav'):
    n=os.path.basename(f)[:-4]; enc(f,f'{OUT}/sfx/{n}.mp3','96k',trimit=True)
