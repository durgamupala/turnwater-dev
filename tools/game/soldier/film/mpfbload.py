# load MPFB2 (GPL code, used only as a tool; output assets are CC0) inside headless bpy 4.2
import bpy, sys, re
sys.path.insert(0, '/home/user/sol/mpfb2/src')
bpy.utils.extension_path_user = lambda *a, **k: '/home/user/sol/mpfb_home'
import mpfb
_src = open('/home/user/sol/mpfb2/src/mpfb/_preferences.py').read()
_DEF = {}
for m in re.finditer(r"(\w+): bpy\.props\.(\w+)Property\((.*?)default=([^,\n)]+)", _src, re.S):
    v = m.group(4).strip()
    try: _DEF[m.group(1)] = eval(v)
    except Exception: _DEF[m.group(1)] = v
_DEF['mpfb_user_data'] = '/home/user/sol/mpfb_home'
mpfb.get_preference = lambda name: _DEF.get(name, '')
mpfb.set_preference = lambda name, value: True
try: mpfb.register()
except Exception as e: print('REGISTER partial', e)
