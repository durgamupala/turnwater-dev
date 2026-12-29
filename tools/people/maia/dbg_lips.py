s=open('/home/user/maia/build_maia.py').read()
i=s.index("# along the edge of the jaw, where the moving chin")
s=s[:i]+"""
r_=np.where((MDEEP0==0)&(dV[:,2]>.10))[0]; L_=dV+mk['smile']+mk['laugh']; lo_=mk['mouth_open'][:,1]<.45*np.percentile(mk['mouth_open'][r_,1],10)
for nm_,q in(('up',r_[~lo_[r_]]),('low',r_[lo_[r_]])):
    o=np.argsort(dV[q,0]); print(nm_); print(np.c_[dV[q][o]*1000,L_[q][o]*1000].round(1)[::2 if len(o)>50 else 1])
"""
exec(compile(s,'b','exec'))
