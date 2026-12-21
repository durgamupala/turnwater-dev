# Launch trim for a rigged animal (21 Dec wolf): smooth spiky tufts in a body region (ears/crown) and keep only the clips
# that pass review. Vertex moves keep skin weights; glTF seam duplicates move together (welded by position).
#   blender -b -P beast_trim.py -- IN_bl.glb OUT_bl.glb SPEC.json
# SPEC: fwd, smooth: [{al:[a,b], zf:[a,b], iters, lam, feather}], keep_clips: [names] (others dropped)
import bpy, sys, json, os
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; SPEC = json.load(open(a[2]))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 60
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
  if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm)
if arm.animation_data: arm.animation_data.action = None
me = body.data; n = len(me.vertices); co = np.zeros(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
mw = np.array(body.matrix_world); W = co @ mw[:3, :3].T + mw[:3, 3]
F = np.array(SPEC.get('fwd', [0, -1, 0]), float); ax = W @ F; al = (ax - ax.min()) / np.ptp(ax); zf = (W[:, 2] - W[:, 2].min()) / np.ptp(W[:, 2])
key = np.round(co / 1e-5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel(); nw = wid.max() + 1
ev = np.zeros(len(me.edges) * 2, int); me.edges.foreach_get('vertices', ev); ev = wid[ev.reshape(-1, 2)]; ev = ev[ev[:, 0] != ev[:, 1]]
ev = np.unique(np.sort(ev, 1), axis=0)
P = np.zeros((nw, 3)); np.add.at(P, wid, co); cnt = np.bincount(wid, minlength=nw); P /= cnt[:, None]
rep = {}
for k, S in enumerate(SPEC.get('smooth', [])):
  def soft(x, r, f): return np.clip(np.minimum((x - r[0]) / f + 0.5, (r[1] - x) / f + 0.5), 0, 1)
  wv = soft(al, S['al'], S.get('feather', 0.03)) * soft(zf, S['zf'], S.get('feather', 0.03))
  ww = np.zeros(nw); np.maximum.at(ww, wid, wv); lam = S.get('lam', 0.5) * ww
  deg = np.bincount(ev.ravel(), minlength=nw).astype(float) + 1e-9
  for _ in range(S.get('iters', 10)):
    s = np.zeros((nw, 3)); np.add.at(s, ev[:, 0], P[ev[:, 1]]); np.add.at(s, ev[:, 1], P[ev[:, 0]])
    P = P + lam[:, None] * (s / deg[:, None] - P)
  rep['smooth%d' % k] = int((ww > 0.5).sum())
Wn = P[wid] @ mw[:3, :3].T + mw[:3, 3]
for wd in SPEC.get('widen', []):   # bushier tail from behind: lateral offset from the part's centreline x factor (per slice along the body)
  gi = {g.index: g.name for g in body.vertex_groups}
  dom = np.array([gi.get(max(v.groups, key=lambda g: g.weight).group, '') if v.groups else '' for v in me.vertices])
  sel = np.array([any(d.startswith(b) for b in wd['bones']) for d in dom])
  lat = np.cross(F, [0, 0, 1.0]); lat /= np.linalg.norm(lat); axv = Wn @ F
  bins = np.round(axv / 0.02).astype(int); f_ = wd.get('factor', 1.35); nsel = 0
  for b in np.unique(bins[sel]):
    m_ = sel & (bins == b); cl = np.median(Wn[m_] @ lat); off = Wn[m_] @ lat - cl
    Wn[m_] += np.outer(off * (f_ - 1), lat); nsel += int(m_.sum())
  rep['widen_' + wd['bones'][0]] = nsel
for sh in SPEC.get('shorten', []):   # shorter/thinner tail tip: pull verts toward a bone's rest head, by that bone's skin weight
  gi = {g.index: g.name for g in body.vertex_groups}; bn = sh['bone']
  anc = np.array(arm.matrix_world @ arm.data.bones[bn].head_local)
  w = np.array([sum(g.weight for g in v.groups if gi.get(g.group, '').startswith(tuple(sh.get('bones', [bn])))) for v in me.vertices])
  w = np.clip(w, 0, 1) ** sh.get('gamma', 1.0); f_ = sh.get('factor', 0.6)
  Wn += (anc - Wn) * ((1 - f_) * w)[:, None]; rep['shorten_' + bn] = int((w > 0.5).sum())
P2 = (Wn - mw[:3, 3]) @ np.linalg.inv(mw[:3, :3]).T
me.vertices.foreach_set('co', P2.ravel()); me.update()
keep = SPEC.get('keep_clips')
if keep:
  for act in list(bpy.data.actions):
    if not any(act.name == c or act.name.startswith(c + '_') or act.name.startswith(c + '.') for c in keep): bpy.data.actions.remove(act)
  rep['clips'] = [x.name for x in bpy.data.actions]
print('TRIM', json.dumps(rep))
for ac in bpy.data.actions: ac.use_frame_range = True; ac.frame_start, ac.frame_end = ac.frame_range
for o_ in bpy.context.selected_objects: o_.select_set(False)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_animations=True, export_animation_mode='ACTIONS', export_skins=True,
                          export_def_bones=True, export_force_sampling=True, export_frame_range=False)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
try:
  import low_spec; print('low_spec', str(low_spec.fix(OUT))[:200])
except Exception as ex: print('low_spec failed', ex)
