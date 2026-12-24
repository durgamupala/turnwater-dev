# The film-look soldier, step 1: a CC0 MakeHuman man in a closed tunic, trousers and boots. sbuild.py out.blend [seed face]
import runpy, sys, os, bpy
K='/home/user/sol/kit/'; runpy.run_path(K+'mpfbload.py')
from mpfb.services.humanservice import HumanService
from mpfb.services.targetservice import TargetService
from mpfb.services.assetservice import AssetService
from mpfb.services.locationservice import LocationService
from mpfb.entities.objectproperties import HumanObjectProperties
OUT=sys.argv[1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bm=HumanService.create_human()
for k,v in dict(gender=1.0,age=.56,muscle=.6,weight=.5,height=.56,proportions=.6,caucasian=.8,african=.06,asian=.14).items(): HumanObjectProperties.set_value(k,v,entity_reference=bm)
TargetService.reapply_macro_details(bm)
T=LocationService.get_mpfb_data('targets')
for f,w in [('nose/nose-hump-incr',.3),('nose/nose-point-width-incr',.3),('cheek/l-cheek-bones-incr',.4),('cheek/r-cheek-bones-incr',.4),('chin/chin-width-incr',.3),('eyes/r-eye-scale-incr',.35),('eyes/l-eye-scale-incr',.35),('head/head-round',.2),('head/head-square',.25)]:
    p=os.path.join(T,f+'.target.gz')
    if os.path.exists(p): TargetService.load_target(bm,p,weight=w)
    else: print('NO TARGET',f)
rig=HumanService.add_builtin_rig(bm,'game_engine')
HumanService.set_character_skin(AssetService.find_asset_absolute_path('middleage_caucasian_male.mhmat',asset_subdir='skins'),bm,skin_type='MAKESKIN')
for sub,fn,typ in [('eyes','high-poly.mhclo','Eyes'),('eyebrows','eyebrow009.mhclo','Eyebrows'),('hair','short02.mhclo','Hair'),('clothes','male_casualsuit02.mhclo','Clothes'),('clothes','shoes03.mhclo','Clothes')]:
    p=AssetService.find_asset_absolute_path(fn,asset_subdir=sub)
    if p is None: print('NO ASSET',fn); continue
    HumanService.add_mhclo_asset(p,bm,asset_type=typ,subdiv_levels=0)
for o in bpy.data.objects: print(o.name,o.type,[len(o.data.vertices),[m.name for m in o.modifiers],[u.name for u in o.data.uv_layers],len(o.vertex_groups)] if o.type=='MESH' else [b.name for b in o.data.bones][:60],[round(x,3) for x in o.dimensions],o.scale[:])
bpy.ops.wm.save_as_mainfile(filepath=OUT)
