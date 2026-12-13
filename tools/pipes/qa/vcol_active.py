"""Make the intended vertex-colour layer the one glTF exports as COLOR_0 (buildings 13 Dec, 041cee24).
bmesh colour layers come out with NO active colour attribute; the exporter (export_vertex_color 'ACTIVE') then writes a
white COLOR_0 and the real wear/dirt/moss colours as COLOR_1, which every renderer and the game ignore.
  exec(open(QA + '/vcol_active.py').read()); vcol_active(objs, prefer=('Col', 'wear', 'dirt'))   # just before export
Prints VCOL_SET name layer per mesh it fixes, VCOL_MANY when a mesh holds more than one layer (only one ships)."""
def vcol_active(objs, prefer=('Col', 'col', 'wear', 'dirt', 'moss', 'Color')):
  for o in objs:
    if getattr(o, 'type', '') != 'MESH': continue
    ca = o.data.color_attributes
    if not len(ca): continue
    want = next((ca.get(n) for n in prefer if ca.get(n) is not None), None) or ca[0]
    if ca.active_color is None or ca.active_color.name != want.name or ca.render_color_index != ca.active_color_index:
      ca.active_color = want; ca.render_color_index = ca.active_color_index; print('VCOL_SET', o.name, want.name)
    if len(ca) > 1: print('VCOL_MANY', o.name, [c.name for c in ca], '-> exports', want.name)
