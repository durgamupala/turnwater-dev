import sys; sys.path.insert(0,'/tmp/snd/scripts')
from lib import *
for f in sys.argv[1:]:
    x=load(f,1)[:,0]
    if len(x)<1000: print('EMPTY',f); continue
    w=int(.02*SR); e=np.sqrt(np.convolve(x**2,np.ones(w)/w,'same'))+1e-9; d=20*np.log10(e); fl=np.percentile(d,15); pk=d.max()
    on=d>max(fl+12,pk-30); segs=[]; i=0
    while i<len(on):
        if on[i]:
            j=i
            while j<len(on) and (on[j] or (j+int(.12*SR)<len(on) and on[j:j+int(.12*SR)].any())): j+=1
            if (j-i)/SR>0.15: segs.append((round(i/SR,2),round(j/SR,2),round(d[i:j].max(),1)))
            i=j
        i+=1
    print(f.split('/')[-1][:50],'dur',round(len(x)/SR,1),'floor',round(fl,1),'peak',round(pk,1),segs[:14])
