# match david_hands colour (Lab-ish per-channel median gain) and roughness to the face skin, on its own image copies
import bpy, sys, os, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
K = float(os.environ.get('HMK', '0.85'))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
def imgs(mat):
    b = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); out = {}
    def up(sock):
        st = [sock]
        while st:
            s = st.pop()
            for l in s.links:
                n = l.from_node
                if n.type == 'TEX_IMAGE': return n
                st += [i for i in n.inputs if i.is_linked]
    for k in ('Base Color', 'Roughness'): out[k] = up(b.inputs[k])
    return b, out
def samp(o, mat_idx, img, sel):
    w, h = img.size; px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(h, w, 4)
    me = o.data; uv = me.uv_layers.active.data; M = o.matrix_world; c = []
    for p in me.polygons:
        if p.material_index != mat_idx or not sel(M @ p.center): continue
        for li in p.loop_indices:
            u, v = uv[li].uv; c.append(px[int((v % 1) * h) % h, int((u % 1) * w) % w, :3])
    return np.array(c)
sc = bpy.data.objects['david_scan']; mi = [m.name for m in sc.data.materials].index('skin_scan')
bs, si = imgs(sc.data.materials[mi])
face = lambda p: p.z > 1.50 and p.y < -0.03 and abs(p.x) < 0.07
fc = samp(sc, mi, si['Base Color'].image, face)
hd = bpy.data.objects['david_hands']; hm = hd.data.materials[0]
if hm.users > 1: hm = hm.copy(); hd.data.materials[0] = hm
bh, hi = imgs(hm)
hc = samp(hd, 0, hi['Base Color'].image, lambda p: True)
g = np.median(fc, 0) / np.maximum(np.median(hc, 0), 1e-3); g = 1 + K * (g - 1)
print('HANDMATCH face', np.round(np.median(fc, 0), 3), 'hand', np.round(np.median(hc, 0), 3), 'gain', np.round(g, 3))
im = hi['Base Color'].image.copy(); im.name = 'hand_col_m'
w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4); px[:, :3] = np.clip(px[:, :3] * g, 0, 1)
im.pixels.foreach_set(px.ravel()); p = '/tmp/dv/hand_col_m.png'; im.filepath_raw = p; im.file_format = 'PNG'; im.save()
im2 = bpy.data.images.load(p); im2.pack(); hi['Base Color'].image = im2
if hi['Roughness'] is not None and si['Roughness'] is not None:
    fr = np.median(samp(sc, mi, si['Roughness'].image, face), 0); hr = np.median(samp(hd, 0, hi['Roughness'].image, lambda p: True), 0)
    print('HANDMATCH rough face', np.round(fr, 3), 'hand', np.round(hr, 3))
    r = hi['Roughness'].image.copy(); px = np.empty(r.size[0] * r.size[1] * 4, np.float32); r.pixels.foreach_get(px); px = px.reshape(-1, 4)
    px[:, :3] = np.clip(px[:, :3] + (fr - hr), 0, 1); r.pixels.foreach_set(px.ravel()); p = '/tmp/dv/hand_rgh_m.png'; r.filepath_raw = p; r.file_format = 'PNG'; r.save()
    r2 = bpy.data.images.load(p); r2.colorspace_settings.name = 'Non-Color'; r2.pack(); hi['Roughness'].image = r2
bh.inputs['Specular IOR Level'].default_value = bs.inputs['Specular IOR Level'].default_value
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
