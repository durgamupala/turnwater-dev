# Writes an item's own ways of use and what belongs with it into the glb's ROOT node extras 'tw' (ITEM_CHECKLIST.md
# sections 1-2; checked by qa/use_gate.py). Merges into any tw JSON already there; rewrites the JSON chunk in place.
#   python3 tw_meta.py ITEM.glb '{"type": "quern", "uses": ["grind"], "contents": [...]}'
import sys, json, struct
def write(glb, meta):
  b = open(glb, 'rb').read(); jl = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + jl]); rest = b[20 + jl:]
  sc = j.get('scenes', [{}])[j.get('scene', 0)]; roots = sc.get('nodes', [0])
  n = j['nodes'][roots[0]]; ex = n.setdefault('extras', {}); tw = ex.get('tw') or {}
  if isinstance(tw, str):
    try: tw = json.loads(tw)
    except Exception: tw = {}
  tw.setdefault('kind', 'item'); tw['type'] = meta.get('type', tw.get('type'))
  have = {u.get('use') for u in tw.get('uses', []) if isinstance(u, dict)}
  tw['uses'] = [u for u in tw.get('uses', []) if isinstance(u, dict)] + [{'use': u} for u in meta.get('uses', []) if u not in have]
  if meta.get('contents'):   # modelled contents already in the glb (with their node) win; listed ones only add what is missing
    have_c = {c.get('id') for c in tw.get('contents', []) or [] if isinstance(c, dict)}
    tw['contents'] = [c for c in tw.get('contents', []) or [] if isinstance(c, dict)] + [c for c in meta['contents'] if c.get('id') not in have_c]
  if meta.get('features'): tw['features'] = sorted(set(tw.get('features', []) or []) | set(meta['features']))
  ex['tw'] = json.dumps(tw)       # same string form the Blender exporter writes
  js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
  open(glb, 'wb').write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + len(rest)) + struct.pack('<II', len(js), 0x4E4F534A) + js + rest)
if __name__ == '__main__':
  write(sys.argv[1], json.loads(sys.argv[2])); print('TW_META', sys.argv[1].split('/')[-1])
