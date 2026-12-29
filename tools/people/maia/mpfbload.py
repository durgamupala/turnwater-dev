import bpy, sys, re
R='/home/user/dl/mpfb/x'
sys.path.insert(0,R)
bpy.utils.extension_path_user=lambda *a,**k:'/home/user/mpfb_home'
import mpfb
_D={}
for m in re.finditer(r"(\w+): bpy\.props\.(\w+)Property\((.*?)default=([^,\n)]+)",open(R+'/mpfb/_preferences.py').read(),re.S):
    v=m.group(4).strip()
    try:_D[m.group(1)]=eval(v)
    except Exception:_D[m.group(1)]=v
_D['mpfb_user_data']='/home/user/mpfb_home'
mpfb.get_preference=lambda n:_D.get(n,'')
mpfb.set_preference=lambda n,v:True
try:mpfb.register()
except Exception as e:print('REGISTER partial',e)
