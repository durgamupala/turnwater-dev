# Use-driven wear for works machines (duet/b3-machine-wear, 15 Dec), Blender side. Run inside invent/craft.py after the
# AO bake when CRAFT_WEAR > 0 (off by default; the value is the strength, 1 = a machine in daily use for years).
# Bakes every atlas texel's world position, normal, pointiness and material class (emission bakes, no extra geometry),
# then works/wear_math.py places polish, oil, water, rust, soot, dust, mud and edge wear from how the form says it is
# used (FEAT, USE, MOVERS, LINKS). Albedo and roughness change here; metalness, the roughness floor and the specular map
# take the result in craft.py after their own bakes (_WEAR). Spec fit.wear (optional): indoor, age, fire/water points.
# CRAFT_WEAR_DUMP=path.npz saves the inputs, so the maths can be tuned without a bake.
import numpy as _np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'works')); import wear_math as _WM
_WS = float(os.environ.get('CRAFT_WEAR', '0'))
_WSPEC = dict(F.get('wear') or {}); _WS *= float(_WSPEC.get('age', 1.0))

def _w_emit(name, build):
  """one emission bake to the atlas (build(m, nt, em) wires the colour); returns (N,4) float pixels"""
  saved = {}
  for m in M.values():
    nt = m.node_tree; out_ = next(nd for nd in nt.nodes if nd.type == 'OUTPUT_MATERIAL'); saved[m.name] = [l.from_socket for l in out_.inputs['Surface'].links]
    em = nt.nodes.new('ShaderNodeEmission'); em.name = 'BAKE_WEM'; build(m, nt, em); nt.links.new(em.outputs[0], out_.inputs['Surface'])
  im = bpy.data.images.new(name, RES, RES, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.generated_color = (0, 0, 0, 0)
  for m in M.values():
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; t.name = 'BAKE'
    uvn = m.node_tree.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'; m.node_tree.links.new(uvn.outputs[0], t.inputs[0]); m.node_tree.nodes.active = t
  bpy.context.view_layer.objects.active = ob; ob.select_set(True); s0_ = sc.cycles.samples; sc.cycles.samples = 1
  bpy.ops.object.bake(type='EMIT', margin=8); sc.cycles.samples = s0_
  for m in M.values():
    out_ = next(nd for nd in m.node_tree.nodes if nd.type == 'OUTPUT_MATERIAL')
    for nd in list(m.node_tree.nodes):
      if nd.name.startswith('BAKE') or (nd.type == 'UVMAP' and nd.uv_map == 'bake'): m.node_tree.nodes.remove(nd)
    for so_ in saved[m.name]: m.node_tree.links.new(so_, out_.inputs['Surface'])
  px = _np.empty(len(im.pixels), dtype=_np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im); return px.reshape(-1, 4)

if _WS > 0:
  import time as _wt; _t0 = _wt.time()
  _bb = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]
  _lo = _np.array([min(c[k] for c in _bb) for k in range(3)], _np.float32) - 0.01; _ext = _np.array([max(c[k] for c in _bb) for k in range(3)], _np.float32) + 0.01 - _lo
  _mcls = {m.name: _WM.classify(m.name, float(m.get('tw_metal', 0)), ' '.join(nd.image.name for nd in m.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image), bool(m.get('tw_clear'))) for m in M.values()}
  def _b_pos(m, nt, em):
    g = nt.nodes.new('ShaderNodeNewGeometry'); g.name = 'BAKE_G'; a_ = nt.nodes.new('ShaderNodeVectorMath'); a_.name = 'BAKE_A'; a_.operation = 'SUBTRACT'; a_.inputs[1].default_value = tuple(float(x) for x in _lo)
    d_ = nt.nodes.new('ShaderNodeVectorMath'); d_.name = 'BAKE_D'; d_.operation = 'DIVIDE'; d_.inputs[1].default_value = tuple(float(x) for x in _ext)
    nt.links.new(g.outputs['Position'], a_.inputs[0]); nt.links.new(a_.outputs[0], d_.inputs[0]); nt.links.new(d_.outputs[0], em.inputs['Color'])
  def _b_nrm(m, nt, em):
    g = nt.nodes.new('ShaderNodeNewGeometry'); g.name = 'BAKE_G'; a_ = nt.nodes.new('ShaderNodeVectorMath'); a_.name = 'BAKE_A'; a_.operation = 'MULTIPLY_ADD'
    a_.inputs[1].default_value = (0.5, 0.5, 0.5); a_.inputs[2].default_value = (0.5, 0.5, 0.5); nt.links.new(g.outputs['Normal'], a_.inputs[0]); nt.links.new(a_.outputs[0], em.inputs['Color'])
  def _b_cls(m, nt, em):
    g = nt.nodes.new('ShaderNodeNewGeometry'); g.name = 'BAKE_G'; c_ = nt.nodes.new('ShaderNodeCombineXYZ'); c_.name = 'BAKE_C'
    nt.links.new(g.outputs['Pointiness'], c_.inputs[0]); c_.inputs[1].default_value = (_WM.CL[_mcls[m.name]] + 0.5) / 16.0; c_.inputs[2].default_value = 1.0
    nt.links.new(c_.outputs[0], em.inputs['Color'])
  _pp = _w_emit('wear_pos', _b_pos); _pn = _w_emit('wear_nrm', _b_nrm); _pq = _w_emit('wear_cls', _b_cls)
  _ix = _np.nonzero(_pq[:, 2] > 0.5)[0]   # texels some face (or its bake margin) covers
  _P = _lo[None, :] + _pp[_ix, :3] * _ext[None, :]; _NN = _pn[_ix, :3] * 2 - 1; _NN /= _np.maximum(_np.linalg.norm(_NN, axis=1, keepdims=True), 1e-6)
  _PT = _pq[_ix, 0].copy(); _CLS = _np.clip((_pq[_ix, 1] * 16).astype(_np.int32), 0, 15)
  _AO = _np.clip(_pa[_ix, 0], 0, 1) if '_pa' in globals() else _np.ones(len(_ix), _np.float32)
  del _pp, _pn, _pq
  _l3 = lambda v: [float(x) for x in v]
  # machines that live under a roof (smithy, pottery, engine and press houses): no rain line or splash, dust instead; spec fit.wear.indoor overrides
  _UNDER_COVER = ('forge', 'kick_wheel', 'hand_press', 'steam_engine', 'line_shaft', 'dynamo', 'robot_cell', 'anvil')
  def _regs(rs): return [{'cyl': [_l3(r_['cyl'][0]), _l3(r_['cyl'][1])], 'r': float(r_['r'])} if 'cyl' in r_ else {'box': [_l3(r_['box'][0]), _l3(r_['box'][1])]} for r_ in rs]
  def _mv(m_):
    d = {'name': m_['name'], 'motion': m_.get('motion'), 'axis': _l3(m_['axis']), 'pivot': _l3(m_['pivot']), 'regions': _regs(m_.get('regions') or []), 'journal_r': m_.get('journal_r'), 'couple': m_.get('couple')}
    if m_.get('rope'):
      la = m_['rope'].get('leave_at'); d['rope'] = {'r': float(m_['rope'].get('r', 0.1)), 'leave_at': _l3(la) if la is not None and not isinstance(la, dict) else None}
    return d
  _ctx = {'feat': [{'name': f.get('name'), 'kind': f.get('kind'), 'pos': _l3(f['pos'])} for f in FEAT], 'use': [(u[0], float(u[1]), float(u[2]), float(u[3])) for u in USE],
          'movers': [_mv(m_) for m_ in (MOVERS if 'MOVERS' in globals() else []) if m_.get('regions') is not None and m_.get('axis') is not None],
          'links': [{'kind': l_.get('kind'), 'regions': _regs(l_.get('regions') or [])} for l_ in (LINKS if 'LINKS' in globals() else [])],
          'indoor': bool(_WSPEC.get('indoor', (it.get('photo') or {}).get('room') or any(k_ in str(it.get('id', '')) for k_ in _UNDER_COVER))), 'fire': _WSPEC.get('fire', []), 'water': _WSPEC.get('water', []), 'strength': _WS, 'seed': SEED}
  _c = out_imgs['albedo']; _pc = _np.empty(len(_c.pixels), dtype=_np.float32); _c.pixels.foreach_get(_pc); _pc = _pc.reshape(-1, 4)
  _r = out_imgs['rough']; _pr = _np.empty(len(_r.pixels), dtype=_np.float32); _r.pixels.foreach_get(_pr); _pr = _pr.reshape(-1, 4)
  if os.environ.get('CRAFT_WEAR_DUMP'):
    import json as _wj
    _np.savez_compressed(os.environ['CRAFT_WEAR_DUMP'], ix=_ix, P=_P, NN=_NN, PT=_PT, CLS=_CLS, AO=_AO, C=_pc[_ix, :3], R=_pr[_ix, 0], res=RES)
    _wj.dump(_ctx, open(os.environ['CRAFT_WEAR_DUMP'][:-4] + '.json', 'w'), default=str)
  _C, _Rg, _Mm, _Ma, _GL, _st = _WM.apply(_P, _NN, _PT, _CLS, _AO, _WM.to_lin(_pc[_ix, :3]), _pr[_ix, 0].copy(), _ctx)
  _pc[_ix, :3] = _WM.to_srgb(_C); _c.pixels.foreach_set(_pc.ravel()); _c.update()
  _pr[_ix, 0] = _pr[_ix, 1] = _pr[_ix, 2] = _Rg; _r.pixels.foreach_set(_pr.ravel()); _r.update()
  _WEAR = {'ix': _ix, 'mm': _Mm, 'ma': _Ma, 'gloss': _GL}
  print('CRAFT_WEAR %.2f texels %d %s %.0fs' % (_WS, len(_ix), ' '.join('%s %s' % (k_, ('%.3f' % v_) if isinstance(v_, float) else v_) for k_, v_ in _st.items()), _wt.time() - _t0))
  del _P, _NN, _PT, _CLS, _AO, _C, _Rg, _pc, _pr
