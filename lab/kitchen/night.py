# the same kitchen in the evening: one lamp, blue dusk outside, the radio
import sys
AR=dict(x.split('=') for x in sys.argv[1:]);src=open('/tmp/lab/kitchen/scene2.py').read();exec(compile(src.replace("if __name__=='__main__':","if 0:"),'scene2','exec'));pose(-.35)
for o in bpy.data.objects:
    if o.name in('sun','sky','door','rim') or o.name.startswith('AIR'): o.hide_render=True
# the morning is still there: her kite against the glass, and what is left of the gun on the hill
sys.path.insert(0,'/tmp/lab/kitchen');import kite;kite.make(Matrix.Translation((.045,fy+.055,1.355))@Matrix.Rotation(math.radians(-24),4,'Y')@Matrix.Rotation(math.radians(-7),4,'X'))
kd={o.name.split('.')[0]:o for o in gun.children_recursive};bpy.context.view_layer.update()
from mathutils import Quaternion
def wreck(n_,loc,ax,an):
    o=kd[n_];W_=o.matrix_world.copy();bc=W_@(sum((Vector(b_) for b_ in o.bound_box),Vector())/8);o.parent=None;o.matrix_world=Matrix.Translation(Vector(loc) if loc else bc)@Quaternion(Vector(ax).normalized(),an).to_matrix().to_4x4()@Matrix.Translation(-bc)@W_
z_=ground(GX,GY-1);wreck('carriage_geo',(GX+.7,GY+1.,z_+1.35),(.3,1,.1),-.62);wreck('barrel_geo',(GX-.6,GY-1.5,z_+1.5),(.1,1,.3),.95);wreck('cradle_geo',(GX+1.6,GY,z_+.9),(1,.3,0),.8);wreck('wheel_right_geo',(GX-3.4,GY-2,ground(GX-3.4,GY-2)+1.25),(1,.25,.2),.45);wreck('wheel_left_geo',(GX+3.1,GY,z_+.25),(0,1,.1),1.35)
km=bpy.data.materials['kite'].node_tree
for q_ in [x for x in km.nodes if x.type=='VALTORGB'][0].color_ramp.elements: q_.color=[v*.45 for v in q_.color[:3]]+[1]      # dusk takes the red down
for o in bpy.data.objects:
    if 'town_house' in o.name or (o.parent and 'town_house' in o.parent.name): o.visible_shadow=False      # no noon shadow on the hill at dusk
for o in gun.children_recursive:
    if 'LOD1' in o.name: o.hide_render=True
for o in bpy.data.objects:
    if o.name.startswith('pane'): o.hide_render=True      # the flame's reflection in the glass read as a stray white dot
    if o.name.startswith('pencil'):
        for m_ in o.data.materials: m_.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.75;m_.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.1
S.hide_render=True;bg.inputs[1].default_value=.16;mx=t if 0 else None
nt=sc.world.node_tree;h_=nt.nodes.new('ShaderNodeHueSaturation');h_.inputs['Saturation'].default_value=.55;m_=nt.nodes.new('ShaderNodeMix');m_.data_type='RGBA';m_.blend_type='MULTIPLY';m_.inputs[0].default_value=1;m_.inputs[7].default_value=(.40,.62,1.25,1);nt.links.new(e.outputs[0] if hasattr(e,'outputs') else [n for n in nt.nodes if n.type=='TEX_ENVIRONMENT'][0].outputs[0],h_.inputs['Color']);nt.links.new(h_.outputs[0],m_.inputs[6]);nt.links.new(m_.outputs[2],[n for n in nt.nodes if n.type=='BACKGROUND'][0].inputs[0])
lx,ly=-.20,1.50;lam,ln=P('vintage_oil_lamp',(lx,ly,TZ),25,.52)
for o in ln:
    if o.type=='MESH' and 'flame' in o.name:
        fm=emit('flame',(1,.60,.24),16);o.data.materials.clear();o.data.materials.append(fm);bpy.context.view_layer.update();bb=[o.matrix_world@Vector(c_) for c_ in o.bound_box];fc=sum(bb,Vector())/8
    if o.type=='MESH' and 'glass' in o.name: o.data.materials.clear();o.data.materials.append(GP);o.visible_shadow=False;o.hide_render=True
print('FLAME',fc[:]);light('POINT','lamp',fc,(0,0,0),float(AR.get("lamp",30)),(1,.68,.40),shadow_soft_size=.012)
p=light('AREA','fire',(-1.7,-.6,.7),(0,1.4,1.2),float(AR.get("fire",24)),(1,.58,.34),shape='RECTANGLE',size=.7,size_y=.6);p.visible_camera=False
cyc(780,1688,int(AR.get('spp',16)),'',0,int(AR.get('pc',30)),float(AR.get('thr',.05)));c_=sc.cycles;c_.max_bounces=8;c_.transmission_bounces=6;c_.diffuse_bounces=4;c_.glossy_bounces=3;c_.transparent_max_bounces=16;c_.sample_clamp_indirect=4
sc.render.image_settings.media_type='MULTI_LAYER_IMAGE';sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER';sc.render.image_settings.color_depth='16';
if AR.get('crop'): x0,x1,y0,y1=map(float,AR['crop'].split(','));r_=sc.render;r_.use_border=r_.use_crop_to_border=True;r_.border_min_x,r_.border_max_x,r_.border_min_y,r_.border_max_y=x0,x1,1-y1,1-y0;sc.camera.data.dof.use_dof=False
if AR.get('book'):       # the notebook alone: 'blank' leaves the right page empty; 'where' colours it by its own coordinates, everything else black, so any page can be laid on later
    leaf=[o for o in bpy.data.objects if o.name.startswith('leaf')];im=lambda o:[n for n in o.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE'][0]
    if AR['book']=='blank':
        for o in leaf:
            if 'page2' in im(o).image.filepath: im(o).image=bpy.data.images.load('/tmp/lab/kitchen/blank.png')
    else:
        def em(c,uv=False):
            m=bpy.data.materials.new('w');m.use_nodes=True;t=m.node_tree;t.nodes.clear();e_=t.nodes.new('ShaderNodeEmission');o_=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e_.outputs[0],o_.inputs[0]);e_.inputs[0].default_value=(*c,1)
            if uv: q=t.nodes.new('ShaderNodeUVMap');z=t.nodes.new('ShaderNodeVectorMath');z.operation='ADD';z.inputs[1].default_value=(0,0,1);t.links.new(q.outputs[0],z.inputs[0]);t.links.new(z.outputs[0],e_.inputs[0])
            return m
        K=em((0,0,0));U_=em((0,0,0),True);good=[o for o in leaf if 'page2' in im(o).image.filepath]
        for o in bpy.data.objects:
            if o.type=='MESH' and o not in good: o.data.materials.clear();o.data.materials.append(K)
            if o.type=='LIGHT': o.hide_render=True
        for o in good: o.data.materials.clear();o.data.materials.append(U_)
        bg.inputs[1].default_value=0;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False
sc.render.filepath=B+'r/'+AR['o']+'_000.exr';bpy.ops.render.render(write_still=True);print('DONE')
