# child.py OUT.blend : Maia's body, a ten-year-old's own form (MakeHuman, CC0). MakeHuman's age .1875 is its child shape, .5 the grown one: .17 to .19 is about ten.
# MAC = macro settings, TX = single changes, as JSON
import runpy,sys,os,bpy,json,glob
runpy.run_path('/home/user/maia/mpfbload.py')
from mpfb.services.humanservice import HumanService
from mpfb.services.targetservice import TargetService
from mpfb.services.locationservice import LocationService
from mpfb.entities.objectproperties import HumanObjectProperties
OUT=sys.argv[-1]; E=os.environ.get
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bm=HumanService.create_human()
M=dict(gender=0.5,age=0.18,muscle=0.5,weight=0.42,height=0.5,proportions=0.5,caucasian=0.35,african=0.25,asian=0.4,cupsize=0.,firmness=.5); M.update(eval(E('MAC','{}')))
for k,v in M.items(): HumanObjectProperties.set_value(k,v,entity_reference=bm)
TargetService.reapply_macro_details(bm)
T=LocationService.get_mpfb_data('targets')
for f,w in eval(E('TX','{}')).items():
    for f_ in ([f.replace('*',s) for s in 'lr'] if '*' in f else [f]):
        p=os.path.join(T,f_+'.target.gz'); TargetService.load_target(bm,p,weight=w) if os.path.exists(p) else print('NO TARGET',f_)
for f in 'eye-left-closure eye-right-closure eyebrows-left-up eyebrows-right-up mouth-open mouth-corner-puller mouth-pursing eyebrows-left-inner-up eyebrows-right-inner-up eyebrows-left-down eyebrows-right-down eye-left-slit eye-right-slit nose-compression mouth-compression'.split(): TargetService.load_target(bm,os.path.join(T,'expression/units/caucasian',f+'.target.gz'),weight=0.)
rig=HumanService.add_builtin_rig(bm,'game_engine')
F=lambda n,s:next(iter(glob.glob('/home/user/mpfb_home/data/%s/**/%s'%(s,n))),None)
for sub,fn,typ in [('eyes','high-poly','Eyes'),('eyebrows','eyebrow008','Eyebrows'),('eyelashes','eyelashes01','Eyelashes'),('teeth','teeth_base','Teeth'),('clothes','shoes04','Clothes')]:
    p=F(fn+'.mhclo',sub)
    if not p: print('NO ASSET',fn); continue
    HumanService.add_mhclo_asset(p,bm,asset_type=typ,subdiv_levels=0)
bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=OUT); print('SAVED')
