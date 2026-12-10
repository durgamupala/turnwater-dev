# Convert a ComfyUI editor workflow (the .json the app saves) into the API "prompt" format, using the running
# server's /object_info so widget values land on the right input names.
#   from ui2api import convert; prompt = convert(ui_json, object_info, drop={246, 323})
SKIP = {'Note', 'MarkdownNote', 'Reroute', 'PrimitiveNode'}
WIDGET_TYPES = {'INT', 'FLOAT', 'STRING', 'BOOLEAN', 'COMBO'}


def _is_widget(spec):
  t = spec[0] if isinstance(spec, (list, tuple)) else spec
  opts = spec[1] if isinstance(spec, (list, tuple)) and len(spec) > 1 and isinstance(spec[1], dict) else {}
  if opts.get('forceInput'): return False, opts
  return (isinstance(t, list) or t in WIDGET_TYPES), opts


def convert(ui, info, drop=()):
  nodes = {n['id']: n for n in ui['nodes']}
  links = {l[0]: (l[1], l[2]) for l in ui['links']}
  out = {}
  for nid, n in nodes.items():
    if n['type'] in SKIP or nid in drop or n.get('mode') in (2, 4): continue
    if n['type'] not in info: raise KeyError('server has no node type %s (node %s)' % (n['type'], nid))
    spec = info[n['type']]['input']
    order = info[n['type']].get('input_order') or {}
    names = []
    for sect in ('required', 'optional'):
      d = spec.get(sect, {}) or {}
      keys = order.get(sect) or list(d.keys())
      names += [(k, d[k]) for k in keys if k in d]
    linked = {i['name']: links[i['link']] for i in n.get('inputs', []) if i.get('link') is not None and i['link'] in links}
    sockets = {i['name'] for i in n.get('inputs', []) if not i.get('widget')}
    wv = n.get('widgets_values')
    if isinstance(wv, dict): wv = [wv.get(k) for k, _ in names]
    wv = list(wv or []); wi = 0; inputs = {}
    for name, s in names:
      w, opts = _is_widget(s)
      # the editor lists every link socket (connected or not) without a 'widget' key; anything else is a widget,
      # including newer types (COLOR, dynamic combos) this file does not know by name
      w = (name not in sockets) and not opts.get('forceInput')
      if w:
        if wi < len(wv): val = wv[wi]; wi += 1
        else: val = opts.get('default')
        t = s[0] if isinstance(s, (list, tuple)) else s
        if t == 'INT':
          if wi < len(wv) and isinstance(wv[wi], str) and wv[wi] in ('fixed', 'randomize', 'increment', 'decrement'): wi += 1
        if name in ('image',) and n['type'] == 'LoadImage' and wi < len(wv) and wv[wi] == 'image': wi += 1
        if val is not None: inputs[name] = val
        t0 = s[0] if isinstance(s, (list, tuple)) else s
        if t0 == 'COMFY_DYNAMICCOMBO_V3':
          # the chosen option's own widgets follow its value; the API names them parent.child
          opt = next((o for o in opts.get('options', []) if o['key'] == val), None)
          for sect in ('required', 'optional'):
            for cn, cs in ((opt or {}).get('inputs', {}).get(sect) or {}).items():
              if wi < len(wv): inputs[name + '.' + cn] = wv[wi]; wi += 1
      if name in linked:
        src, slot = linked[name]
        inputs[name] = [str(src), slot]
    out[str(nid)] = {'class_type': n['type'], 'inputs': inputs}
  # drop links to nodes we removed, and nodes nothing needs is fine (server only runs what outputs need)
  for nid, n in out.items():
    for k, v in list(n['inputs'].items()):
      if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str) and v[0] not in out and v[0].isdigit(): del n['inputs'][k]
  return out
