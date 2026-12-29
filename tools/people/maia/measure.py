# measure.py EX.npz : her measures beside those of real ten-year-olds (all in cm, at a standing height of 132)
import numpy as np,sys
from scipy.spatial import ConvexHull
z=np.load(sys.argv[1],allow_pickle=True); g=(z['body|grp|HelperGeometry']<.01)&(z['body|grp|body']>.99) if 'body|grp|body' in z else z['body|grp|HelperGeometry']<.01; V=z['body|V']; bn=[str(b) for b in z['bn']]; J=lambda n:z['bh'][bn.index(n)]; Q=z['body|Q']
P=V[g]; h=P[:,1].max()-P[:,1].min(); H=float(sys.argv[2]) if len(sys.argv)>2 else 132.; k=H/h; y0=P[:,1].min(); W=z['body|W']; w=lambda *n:sum(W[:,bn.index(a)] for a in n)
arm=w(*[b for b in bn if b[-2:] in('_l','_r') and b[:4] in('uppe','lowe','hand','inde','midd','ring','pink','thum')]); leg=lambda s:w('thigh_'+s,'calf_'+s,'foot_'+s,'ball_'+s)
EDG=np.unique(np.sort(np.r_[Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]],1),axis=0); EDG=EDG[g[EDG].all(1)&(EDG[:,0]!=EDG[:,1])]
def girth(m,at,ax):   # a tape measure: the hull of the cut
    ax=ax/np.linalg.norm(ax); d=(V-at)@ax; e=EDG[m[EDG].any(1)&((d[EDG[:,0]]>0)!=(d[EDG[:,1]]>0))]
    if len(e)<4: return 0.
    t=d[e[:,0]]/(d[e[:,0]]-d[e[:,1]]); p=V[e[:,0]]*(1-t)[:,None]+V[e[:,1]]*t[:,None]-at; u=np.cross(ax,[.3,.2,1]); u/=np.linalg.norm(u); v=np.cross(ax,u); return ConvexHull(np.c_[p@u,p@v]).area*k
hd=g&(w('head')>.6) if 'head' in bn else g&(w('Head')>.6); L=lambda a,b:np.linalg.norm(J(a)-J(b))*k
ey=z['high-poly|V'][:,1].mean(); top=P[:,1].max(); face=V[hd&(V[:,2]>V[hd][:,2].max()-.05)]; nz=np.argmax(np.where(hd,V[:,2],-9)); 
chin=V[g&(np.abs(V[:,0])<.008)&(V[:,2]>V[nz,2]-.045)&(V[:,1]<V[nz,1]-.03)&(V[:,1]>V[nz,1]-.12)]
# chin: the lowest point ahead of the throat
cy=None
for y in np.arange(V[nz,1]-.03,V[nz,1]-.13,-.001):
    s=V[g&(np.abs(V[:,0])<.012)&(np.abs(V[:,1]-y)<.0015)]
    if len(s) and s[:,2].max()<V[nz,2]-.045: cy=y; break
cr=min(V[g&(np.abs(V[:,0])<.006)&(np.abs(V[:,2]-J('thigh_l')[2])<.02)&(V[:,1]<J('pelvis')[1]+.02)][:,1],default=0)
up=np.array([0,1.,0])
torso=(arm<.3); yy=lambda f:y0+f*h
hl=J('hand_l'); mt=V[g&(w('middle_03_l')>.5)]; dd=(J('middle_01_l')-hl); dd/=np.linalg.norm(dd)
R=[('head height chin to crown',(top-(cy or 0))*k,20.4),('heads tall',h/(top-(cy or 0)),6.45),('head girth',max(girth(hd,np.array([0,y,J('head' if 'head' in bn else 'Head')[2]]),up) for y in np.linspace(ey+.01,ey+.06,8)),52.),('head breadth',np.ptp(V[hd&(V[:,1]>ey+.03)][:,0])*k,14.0),('head depth',np.ptp(V[hd&(V[:,1]>ey+.02)][:,2])*k,18.0),
('eye height in the head 0..1',(ey-cy)/(top-cy) if cy else 0,.47),('neck girth',min(girth(torso,J('neck_01')*(1-t)+J('head')*t,J('head')-J('neck_01')) for t in np.linspace(.35,1.1,8)),27.0),('shoulder joints apart',2*abs(J('upperarm_l')[0])*k,25.0),
('chest girth',girth(torso,np.array([0,J('upperarm_l')[1]-.065*h/1.32,0]),up),62.),('waist girth',min(girth(torso,np.array([0,y,0]),up) for y in np.linspace(J('pelvis')[1]+.03,J('upperarm_l')[1]-.12,8)),56.),('hip girth',max(girth(torso,np.array([0,y,0]),up) for y in np.linspace(cr+.01,J('pelvis')[1],6)),67.),
('crotch height',(cr-y0)*k,60.),('knee height',(J('calf_l')[1]-y0)*k,36.5),('upper arm, joint to joint',L('upperarm_l','lowerarm_l'),22.0),('forearm',L('lowerarm_l','hand_l'),18.8),('hand length',((mt-hl)@dd).max()*k,14.6),('foot length',np.ptp(V[g&(w('foot_l','ball_l')>.5)][:,2])*k,20.3),
('upper arm girth',girth(w('upperarm_l','lowerarm_l')>.5,(J('upperarm_l')+J('lowerarm_l'))/2,J('lowerarm_l')-J('upperarm_l')),19.5),('forearm girth',max(girth(w('lowerarm_l')>.5,J('lowerarm_l')*(1-t)+J('hand_l')*t,J('hand_l')-J('lowerarm_l')) for t in(.15,.25,.35)),18.5),('wrist girth',girth(w('lowerarm_l','hand_l')>.5,J('hand_l')*.95+J('lowerarm_l')*.05,J('hand_l')-J('lowerarm_l')),12.8),
('thigh girth',girth(leg('l')>.5,J('thigh_l')*.6+J('calf_l')*.4,up),37.),('knee girth',girth(leg('l')>.5,J('calf_l'),up),28.5),('calf girth',max(girth(leg('l')>.5,J('calf_l')*(1-t)+J('foot_l')*t,up) for t in(.2,.3,.4)),26.5),('ankle girth',min(girth(leg('l')>.5,J('calf_l')*(1-t)+J('foot_l')*t,up) for t in(.75,.85,.92)),18.0)]
print(f'raw height {h:.3f}  scale {k/100:.4f}'); [print(f'{a:32s}{b:7.1f}{c:7.1f}  {100*(b/c-1):+5.0f}%') for a,b,c in R]
