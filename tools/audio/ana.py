import sys,numpy as np,soundfile as sf,subprocess,io
def load(f,sr=48000):
    p=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True)
    return np.frombuffer(p.stdout,np.float32),sr
for f in sys.argv[1:]:
    x,sr=load(f); w=sr*5; print('##',f,len(x)/sr,'s peak',np.abs(x).max().round(3))
    rows=[]
    for i in range(0,len(x)-w,w):
        s=x[i:i+w]; S=np.abs(np.fft.rfft(s*np.hanning(w)))**2; fr=np.fft.rfftfreq(w,1/sr)
        tot=S.sum()+1e-12
        b=[S[(fr>=a)&(fr<c)].sum()/tot for a,c in ((0,200),(200,1000),(1000,4000),(4000,24000))]
        # speech-ish modulation: 3-6Hz envelope modulation in 300-3000 band
        rows.append(f"{i//sr:4d}s {20*np.log10(np.sqrt((s**2).mean())+1e-9):6.1f}dB cen{(fr*S).sum()/tot:6.0f} "+' '.join(f'{v:.2f}' for v in b))
    print('\n'.join(rows[:60]))
