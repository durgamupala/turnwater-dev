"""Bram's two lines at the dough are the ones he says in the approved film: cut out of its sound, levelled like his other lines, and added to bramlines.ts.
   film_lines.py GAME_DIR   (needs numpy and ffmpeg only)"""
import sys,re,subprocess,numpy as np,wave
G=sys.argv[1];SR=24000;CUT={'why':(1.45,2.74,"I don\\u2019t know why I\\u2019m here."),'awful':(5.36,6.92,"Your flour is terrible.")}
raw=subprocess.run(['ffmpeg','-v','error','-i',G+'/public/foot/film/bram.mp4','-ac','1','-ar',str(SR),'-f','s16le','-'],capture_output=True,check=True).stdout
film=np.frombuffer(raw,'<i2')/32768;f=G+'/src/foot/bramlines.ts';s=open(f).read()
for k,(a,b,t) in CUT.items():
    x=film[int(a*SR):int(b*SR)].copy();n=480;x[:n]*=np.linspace(0,1,n);x[-1800:]*=np.linspace(1,0,1800)
    r=np.sqrt(np.mean(x[np.abs(x)>.02*np.abs(x).max()]**2));x=np.tanh(x*(.13/r)/.9)*.9
    p=(x*32767).astype('<i2').tobytes();subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','1','-i','-','-b:a','64k',f'{G}/public/audio/voice/bram_{k}.mp3'],input=p,check=True)
    hop=SR//30;y=np.pad(x,512);w=np.hanning(1025)[:-1];S=np.array([np.abs(np.fft.rfft(y[i:i+1024]*w)) for i in range(0,len(x),hop) if i+1024<=len(y)]).T;fr=np.fft.rfftfreq(1024,1/SR)
    v=np.sqrt((S[(fr>200)&(fr<3000)]**2).sum(0));h=np.sqrt((S[fr>4000]**2).sum(0));q=v/np.percentile(v,95);q=np.clip((q-.08)/.92,0,1)**.65*np.clip(1.35-.9*h/(v+1e-6),.25,1)
    env=''.join(str(int(round(min(1,c)*9))) for c in q);line=f"  {k}: {{ say: \"{t}\", d: {len(x)/SR:.2f}, env: '{env}' }},\n"
    s=re.sub(rf'  {k}: \{{.*\n','',s);s=s.replace('};\nexport type',line+'};\nexport type');print(line)
open(f,'w').write(s)
