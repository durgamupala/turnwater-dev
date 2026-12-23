# rfilm.py out pc spp q0,q1,...   |  frames named by number; blur=1 uses motion between neighbours
import sys
AR=dict(x.split('=') for x in sys.argv[1:]);src=open('/tmp/lab/kitchen/scene2.py').read();exec(compile(src.replace("if __name__=='__main__':","if 0:"),'scene2','exec'))
a=AR;cyc(780,1688,int(a.get('spp',16)),'',0,int(a.get('pc',30)),float(a.get('thr',.05)))
c_=sc.cycles;c_.max_bounces=8;c_.transmission_bounces=6;c_.diffuse_bounces=4;c_.glossy_bounces=3;c_.transparent_max_bounces=16;c_.sample_clamp_indirect=6;sc.render.use_persistent_data=True
sc.render.image_settings.media_type='MULTI_LAYER_IMAGE';sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER';sc.render.image_settings.color_depth='16'
if a.get('hide'): [setattr(o,'hide_render',True) for o in sc.objects if o.name.startswith(tuple(a['hide'].split(',')))]
Q=[float(x) for x in a['q'].split(',')];ids=[int(x) for x in a['i'].split(',')] if 'i' in a else list(range(len(Q)));import time,os
if a.get('crop'): x0,x1,y0,y1=map(float,a['crop'].split(','));r_=sc.render;r_.use_border=r_.use_crop_to_border=True;r_.border_min_x,r_.border_max_x,r_.border_min_y,r_.border_max_y=x0,x1,1-y1,1-y0   # part of the picture, measured from its top left
if a.get('blur'):
    for k,q in enumerate(Q): pose(q,k+1)
    for o in bpy.data.objects:
        if o.animation_data and o.animation_data.action:
            for l in o.animation_data.action.layers:
                for st in l.strips:
                    for cb in st.channelbags:
                        for fc in cb.fcurves:
                            for kp in fc.keyframe_points: kp.interpolation='LINEAR'
    sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.45
t0=time.time();end=float(a.get('max',540))
if a.get('sharp'): sc.camera.data.dof.use_dof=False      # the eye has moved here: nothing it looks at is out of focus
for k,q in enumerate(Q):
    f=f"{B}r/{a['o']}_{ids[k]:03d}.exr"
    if os.path.exists(f) and not a.get('force'): continue
    if time.time()-t0>end: print('STOP before',ids[k]);break
    pose(q)
    if a.get('blur'): sc.frame_set(k+1)
    if a.get('noshell'): S.hide_render=True
    if a.get('mask'):
        c_.use_denoising=False;sc.camera.data.dof.use_dof=False
        for o in bpy.data.objects:
            if o.name.startswith(('pane','tooth','shard','AIR','spl','bits','BAR')) or o.name.startswith('WH') and q>0: o.hide_render=True
    sc.render.filepath=f;bpy.ops.render.render(write_still=True);print('FRAME',ids[k],q,round(time.time()-t0),flush=True)
