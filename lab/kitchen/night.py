# the same kitchen in the evening: one lamp, blue dusk outside, the radio
import sys
AR=dict(x.split('=') for x in sys.argv[1:]);src=open('/tmp/lab/kitchen/scene2.py').read();exec(compile(src.replace("if __name__=='__main__':","if 0:"),'scene2','exec'));pose(-.35)
for o in bpy.data.objects:
    if o.name in('sun','sky','door','rim') or o.name.startswith('AIR'): o.hide_render=True
for o in gun.children_recursive: o.hide_render=True
S.hide_render=True;bg.inputs[1].default_value=.16;mx=t if 0 else None
nt=sc.world.node_tree;h_=nt.nodes.new('ShaderNodeHueSaturation');h_.inputs['Saturation'].default_value=.55;m_=nt.nodes.new('ShaderNodeMix');m_.data_type='RGBA';m_.blend_type='MULTIPLY';m_.inputs[0].default_value=1;m_.inputs[7].default_value=(.40,.62,1.25,1);nt.links.new(e.outputs[0] if hasattr(e,'outputs') else [n for n in nt.nodes if n.type=='TEX_ENVIRONMENT'][0].outputs[0],h_.inputs['Color']);nt.links.new(h_.outputs[0],m_.inputs[6]);nt.links.new(m_.outputs[2],[n for n in nt.nodes if n.type=='BACKGROUND'][0].inputs[0])
lx,ly=-.20,1.50;lam,ln=P('vintage_oil_lamp',(lx,ly,TZ),25,.52)
for o in ln:
    if o.type=='MESH' and 'flame' in o.name:
        fm=emit('flame',(1,.60,.24),16);o.data.materials.clear();o.data.materials.append(fm);bpy.context.view_layer.update();bb=[o.matrix_world@Vector(c_) for c_ in o.bound_box];fc=sum(bb,Vector())/8
    if o.type=='MESH' and 'glass' in o.name: o.data.materials.clear();o.data.materials.append(GP);o.visible_shadow=False
print('FLAME',fc[:]);light('POINT','lamp',fc,(0,0,0),float(AR.get("lamp",30)),(1,.68,.40),shadow_soft_size=.012)
p=light('AREA','fire',(-1.7,-.6,.7),(0,1.4,1.2),float(AR.get("fire",24)),(1,.58,.34),shape='RECTANGLE',size=.7,size_y=.6);p.visible_camera=False
cyc(780,1688,int(AR.get('spp',16)),'',0,int(AR.get('pc',30)),float(AR.get('thr',.05)));c_=sc.cycles;c_.max_bounces=8;c_.transmission_bounces=6;c_.diffuse_bounces=4;c_.glossy_bounces=3;c_.transparent_max_bounces=16;c_.sample_clamp_indirect=4
sc.render.image_settings.media_type='MULTI_LAYER_IMAGE';sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER';sc.render.image_settings.color_depth='16';sc.render.filepath=B+'r/'+AR['o']+'_000.exr';bpy.ops.render.render(write_still=True);print('DONE')
