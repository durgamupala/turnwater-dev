# bpy: apply tone_img.py to a tribe face glb (Material_0 image + Material_0_face image)
import bpy, sys, os, subprocess
a=sys.argv[sys.argv.index('--')+1:]
src,out,pid=a[:3]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
def img_of(mat):
    for n in mat.node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED':
            l=n.inputs['Base Color'].links
            if l and l[0].from_node.type=='TEX_IMAGE': return l[0].from_node.image
mb=bpy.data.materials.get('Material_0'); mf=bpy.data.materials.get('Material_0_face')
ib=img_of(mb); iff=img_of(mf) if mf else None
d='/tmp/tr/tone/w_'+pid; os.makedirs(d,exist_ok=True)
names={}
for im,n in ((ib,'b'),(iff,'f')):
    if im: names[n]=im.name; im.filepath_raw=f'{d}/{n}.png'; im.file_format='PNG'; im.save()
# head mask in UV: triangles mostly weighted to head/neck keep their original colour (hair, ears)
from PIL import Image, ImageDraw
W,H=ib.size; mimg=Image.new('L',(W,H),0); dr=ImageDraw.Draw(mimg)
for ob in bpy.data.objects:
    if ob.type!='MESH' or not ob.data.uv_layers: continue
    gi=[g.index for g in ob.vertex_groups if g.name.lower() in ('head','neck_01','neck_02')]
    if not gi: continue
    me=ob.data; uv=me.uv_layers[0].data; print('UVL',[u.name for u in me.uv_layers])
    hw={}
    for v in me.vertices:
        hw[v.index]=sum(g.weight for g in v.groups if g.group in gi)
    for p in me.polygons:
        if mb and ob.material_slots and p.material_index<len(ob.material_slots) and ob.material_slots[p.material_index].material not in (mb,mf): continue
        if min(hw[v] for v in p.vertices)<0.5: continue
        pts=[(uv[l].uv[0]*W,(1-uv[l].uv[1])*H) for l in p.loop_indices]
        xs=[q[0] for q in pts]; ys=[q[1] for q in pts]
        if max(xs)-min(xs)>0.06*W or max(ys)-min(ys)>0.06*H: continue
        dr.polygon(pts,fill=255,outline=255)
mimg.save(f'{d}/headmask.png')
fpath=f'{d}/f.png' if iff else f'{d}/b.png'
r=subprocess.run(['python3','/tmp/tr/tone/tone_img.py',f'{d}/b.png',fpath,f'{d}/bo.png',f'{d}/fo.png',pid,f'{d}/viz.jpg',f'{d}/headmask.png'],capture_output=True,text=True)
print(r.stdout, r.stderr[-800:])
for im,n in ((ib,'bo'),(iff,'fo')):
    if im:
        new=bpy.data.images.load(f'{d}/{n}.png'); W,H=new.size
        px=[0.0]*(W*H*4); new.pixels.foreach_get(px)
        if im.packed_file: im.unpack(method='REMOVE') if False else None
        im.pixels.foreach_set(px); im.update(); im.pack()
        bpy.data.images.remove(new); im.name=names[n[0]]
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB')
print('TONED',out)
