# The woman: adult (30), about 1.70 m, MPFB CC0 body, fitted knit top, slim trousers. build.py OUT.blend
import runpy,sys,os,bpy,json
runpy.run_path('mpfbload.py')
from mpfb.services.humanservice import HumanService
from mpfb.services.targetservice import TargetService
from mpfb.services.assetservice import AssetService
from mpfb.services.locationservice import LocationService
from mpfb.entities.objectproperties import HumanObjectProperties
OUT=sys.argv[-1]; E=os.environ.get
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bm=HumanService.create_human()
M=dict(gender=0.0,age=0.55,muscle=0.58,weight=0.47,height=float(E('HGT','.56')),proportions=0.72,caucasian=0.5,african=0.2,asian=0.3,cupsize=.45,firmness=.6)
M.update(json.loads(E('MAC','{}')))
for k,v in M.items(): HumanObjectProperties.set_value(k,v,entity_reference=bm)
TargetService.reapply_macro_details(bm)
T=LocationService.get_mpfb_data('targets')
for f,w in json.loads(E('TX','{}')).items():
    p=os.path.join(T,f+'.target.gz')
    if os.path.exists(p): TargetService.load_target(bm,p,weight=w)
    else: print('NO TARGET',f)
for f in 'eye-left-closure eye-right-closure eyebrows-left-up eyebrows-right-up mouth-open mouth-corner-puller mouth-pursing eyebrows-left-inner-up eyebrows-right-inner-up eyebrows-left-down eyebrows-right-down eye-left-slit eye-right-slit nose-compression mouth-compression'.split():
    TargetService.load_target(bm,os.path.join(T,'expression/units/caucasian',f+'.target.gz'),weight=0.0)
rig=HumanService.add_builtin_rig(bm,'game_engine')
import glob
F=lambda n,s:next(iter(glob.glob('/home/user/mpfb_home/data/%s/**/%s'%(s,n))+glob.glob('/home/user/mpfb_home/data/%s/*/%s'%(s,n))),None)
HumanService.set_character_skin(F(E('SKIN','young_caucasian_female')+'.mhmat','skins'),bm,skin_type='MAKESKIN')
for sub,fn,typ in [('eyes','high-poly','Eyes'),('eyebrows',E('BROW','eyebrow001'),'Eyebrows'),('eyelashes','eyelashes01','Eyelashes'),('teeth','teeth_base','Teeth'),('hair',E('HAIR','ponytail01'),'Hair')]+[('clothes',c,'Clothes') for c in E('CLOTHES','toigo_fisherman_sweater,punkduck_female_tight_jeans,shoes04').split(',')]:
    p=F(fn+'.mhclo',sub)
    if not p: print('NO ASSET',fn); continue
    HumanService.add_mhclo_asset(p,bm,asset_type=typ,subdiv_levels=0)
for o in bpy.data.objects: print('OBJ',o.name,o.type,len(o.data.vertices) if o.type=='MESH' else [ (b.name,tuple(round(x,3) for x in b.head_local)) for b in o.data.bones if b.name in('head','neck_01','thigh_l','calf_l','foot_l','upperarm_l','lowerarm_l','hand_l')])
bpy.context.view_layer.update()
import numpy as np
dg=bpy.context.evaluated_depsgraph_get(); me=bm.evaluated_get(dg).to_mesh(); v=np.array([x.co for x in me.vertices]); print('Z',v[:,2].min(),v[:,2].max())
bpy.ops.wm.save_as_mainfile(filepath=OUT); print('SAVED')
