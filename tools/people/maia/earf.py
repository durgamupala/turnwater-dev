import numpy as np
d=np.load('wr.npz'); SV,SF=d['SV'],d['SF']; C=SV[SF].mean(1); sk=~d['hairf']&(d['green']<12)
for sd in(1,-1):
    print(sd)
    for y in np.arange(1.50,1.62,.008):
        m=sk&(abs(C[:,1]-y)<.004)&(C[:,0]*sd>.045)&(C[:,2]<.09); 
        if m.sum(): c=C[m]; i=np.argmin(c[:,2]); j=np.argmax(c[:,0]*sd); print(y.round(3),m.sum(),'back z',c[i].round(3),'outer',c[j].round(3))
    e=np.load('ex.npz')
S=1.029; b=e['body|V']; g=e['body|grp|ears']>.5; 
for sd in(1,-1): q=b[g&(b[:,0]*sd>0)]*S; print('mpfb ear',q.min(0).round(3),q.max(0).round(3))
