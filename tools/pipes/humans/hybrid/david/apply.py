# swap edited images into the glb: env SCAN_IMG BODY_IMG ; args IN OUT
import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:]; G,OUT=a
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=G)
def swap(objn,path,q=None):
  if not path: return
  im=bpy.data.images.load(path); im.name=os.path.splitext(os.path.basename(path))[0]
  o=bpy.data.objects[objn]
  for m in o.data.materials:
    for n in m.node_tree.nodes:
      if n.type=='TEX_IMAGE' and n.image and n.image.colorspace_settings.name=='sRGB' and n.image.size[0]>=1024 and 'nrm' not in n.image.name and 'rgh' not in n.image.name:
        print('SWAP',m.name,n.image.name,'->',im.name); n.image=im
swap('david_scan',os.environ.get('SCAN_IMG')); swap('dress_body',os.environ.get('BODY_IMG'))
def maps(objn,mat,nrm,rgh):
  if not nrm: return
  m=bpy.data.materials[mat]; nt=m.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
  uvn=None
  ni=nt.nodes.new('ShaderNodeTexImage'); ni.image=bpy.data.images.load(nrm); ni.image.colorspace_settings.name='Non-Color'
  nm=nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=float(os.environ.get('NSTR','1'))
  nt.links.new(ni.outputs['Color'],nm.inputs['Color']); nt.links.new(nm.outputs['Normal'],b.inputs['Normal'])
  ri=nt.nodes.new('ShaderNodeTexImage'); ri.image=bpy.data.images.load(rgh); ri.image.colorspace_settings.name='Non-Color'
  nt.links.new(ri.outputs['Color'],b.inputs['Roughness'])
  if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value=float(os.environ.get('SPEC','.5'))
  print('MAPS',mat)
maps('dress_body','skin.001',os.environ.get('BODY_NRM'),os.environ.get('BODY_RGH'))
maps('david_scan','skin_scan',os.environ.get('SCAN_NRM'),os.environ.get('SCAN_RGH'))
if os.environ.get('BACK_RGB'):
  m=bpy.data.materials['back_skin']; nt=m.node_tree; b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
  for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
  b.inputs['Base Color'].default_value=[float(x) for x in os.environ['BACK_RGB'].split(',')]+[1]; print('BACK set')
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_image_format='AUTO',export_jpeg_quality=92)
print('WROTE',OUT)
