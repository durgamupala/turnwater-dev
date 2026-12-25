# The film-look soldier, step 1: a CC0 MakeHuman man in a closed tunic, trousers and boots. sbuild.py out.blend [seed face]
import runpy, sys, os, bpy
K=os.path.dirname(os.path.abspath(__file__))+'/'; runpy.run_path(K+'mpfbload.py')
from mpfb.services.humanservice import HumanService
from mpfb.services.targetservice import TargetService
from mpfb.services.assetservice import AssetService
from mpfb.services.locationservice import LocationService
from mpfb.entities.objectproperties import HumanObjectProperties
OUT=sys.argv[1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bm=HumanService.create_human()
MAN=sys.argv[2] # a: older, broad jaw; b: lean and young; c: round face
both=lambda n,w:[(n.replace('/','/'+q+'-'),w) for q in 'lr']
MACRO=dict(a=dict(age=.68,muscle=.82,weight=.64),b=dict(age=.44,muscle=.80,weight=.50),c=dict(age=.56,muscle=.78,weight=.72))[MAN]
for k,v in dict(gender=1.0,height=.56,proportions=.6,caucasian=.8,african=.06,asian=.14,**MACRO).items(): HumanObjectProperties.set_value(k,v,entity_reference=bm)
TargetService.reapply_macro_details(bm)
T=LocationService.get_mpfb_data('targets')
BODY=[('torso/measure-shoulder-dist-incr',.55),('torso/torso-scale-horiz-incr',.25),('torso/torso-scale-depth-incr',.3),('neck/measure-neck-circ-incr',.75),('neck/neck-scale-depth-incr',.3),('neck/neck-scale-horiz-incr',.35),('hands/measure-wrist-circ-incr',.8),*both('hands/hand-scale-incr',.35),*both('hands/hand-fingers-diameter-incr',.5),*both('arms/lowerarm-muscle-incr',.5),*both('arms/upperarm-muscle-incr',.4)]
FACE=dict(a=[('head/head-square',.75),('head/head-rectangular',.2),('chin/chin-width-incr',.75),('chin/chin-bones-incr',.6),('chin/chin-prominent-incr',.35),('nose/nose-hump-incr',.6),('nose/nose-scale-horiz-incr',.45),('nose/nose-scale-vert-incr',.3),('nose/nose-point-down',.3),('forehead/forehead-scale-vert-incr',.15),*both('cheek/cheek-bones-incr',.5),*both('cheek/cheek-inner-decr',.4),*both('eyes/eye-bag-incr',.6),*both('eyes/eye-height2-incr',.32),*both('eyes/eye-height1-incr',.2),*both('eyes/eye-height3-incr',.2),('mouth/mouth-laugh-lines-in',.7),('mouth/mouth-scale-horiz-incr',.35),('mouth/mouth-angles-down',.25)],
b=[('head/head-oval',.5),('head/head-triangular',.0),('head/head-rectangular',.35),('head/head-fat-decr',.3),('chin/chin-height-incr',.3),('chin/chin-width-decr',.2),('nose/nose-scale-vert-incr',.35),('nose/nose-point-width-decr',.3),('nose/nose-greek-incr',.35),*both('cheek/cheek-volume-decr',.15),*both('cheek/cheek-bones-incr',.4),*both('eyes/eye-scale-incr',.45),*both('eyes/eye-height2-incr',.32),*both('eyes/eye-height1-incr',.2),*both('eyes/eye-height3-incr',.2),('mouth/mouth-scale-horiz-incr',.15),('mouth/mouth-lowerlip-volume-incr',.25),('head/head-scale-vert-incr',.2)],
c=[('head/head-round',.85),('head/head-fat-incr',.55),('chin/chin-height-decr',.35),('chin/chin-width-incr',.4),('nose/nose-volume-incr',.5),('nose/nose-point-width-incr',.6),('nose/nose-point-up',.35),('nose/nose-scale-horiz-incr',.3),*both('cheek/cheek-volume-incr',.7),*both('eyes/eye-scale-incr',.35),*both('eyes/eye-height2-incr',.32),*both('eyes/eye-height1-incr',.2),*both('eyes/eye-height3-incr',.2),*both('eyes/eye-bag-incr',.3),('mouth/mouth-laugh-lines-in',.4),('neck/neck-double-incr',.35),('head/head-scale-horiz-incr',.25)])[MAN]
for f,w in BODY+FACE:
    p=os.path.join(T,f+'.target.gz')
    if w<=0: continue
    if os.path.exists(p): TargetService.load_target(bm,p,weight=w)
    else: print('NO TARGET',f)
rig=HumanService.add_builtin_rig(bm,'game_engine')
HumanService.set_character_skin(AssetService.find_asset_absolute_path(dict(a='old_caucasian_male.mhmat',b='young_caucasian_male.mhmat',c='middleage_caucasian_male.mhmat')[MAN],asset_subdir='skins'),bm,skin_type='MAKESKIN')
for sub,fn,typ in [('eyes','high-poly.mhclo','Eyes'),('eyebrows',dict(a='eyebrow010.mhclo',b='eyebrow001.mhclo',c='eyebrow009.mhclo')[MAN],'Eyebrows'),('hair','short02.mhclo','Hair'),('clothes','male_casualsuit02.mhclo','Clothes'),('clothes','shoes03.mhclo','Clothes')]:
    p=AssetService.find_asset_absolute_path(fn,asset_subdir=sub)
    if p is None: print('NO ASSET',fn); continue
    HumanService.add_mhclo_asset(p,bm,asset_type=typ,subdiv_levels=0)
for o in bpy.data.objects: print(o.name,o.type,[len(o.data.vertices),[m.name for m in o.modifiers],[u.name for u in o.data.uv_layers],len(o.vertex_groups)] if o.type=='MESH' else [b.name for b in o.data.bones][:60],[round(x,3) for x in o.dimensions],o.scale[:])
bpy.ops.wm.save_as_mainfile(filepath=OUT)
