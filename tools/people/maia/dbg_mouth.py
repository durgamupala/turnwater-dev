import re
s=open('/home/user/her/gymbind.py').read(); i=s.index("te.update(name='woman_teeth',rough=.28"); s=s[:i]+'''
im=cv2.imread('h_col.png'); u=hd['uv']; c=im[(np.clip(u[:,1],0,1)*2047).astype(int),(np.clip(u[:,0],0,1)*2047).astype(int)].astype(int); 
P=hd['V']; bag=(np.abs(c-np.array([23,24,43])).max(1)<30)&(P[:,1]<1.55)&(np.abs(P[:,0])<.05)&(P[:,2]>.02)
print('bag',bag.sum(),P[bag].min(0).round(4),P[bag].max(0).round(4),'px',c[bag].mean(0)); print('teeth up',tv_[low==0].min(0).round(4),tv_[low==0].max(0).round(4),'low',tv_[low==1].min(0).round(4),tv_[low==1].max(0).round(4))
np.savez('/tmp/bag.npz',V=body,vh=vh,bagv=np.unique(hd['vi'][bag]),mo=mk['mouth_open'],sm=mk['smile'],tv=tv_,low=low,lb=lb_,F=d['body|Q'],hv=hd['vi'],hF=hd['F'],lm=wr_['a'])
raise SystemExit'''
exec(s)
