"""Shared material word list (material_words.json): one judgment of what a material name says it is, for low_spec.py,
glb_audit.py, glb_fix.py/.mjs and household/make.py. classify(name) -> 'metal' | 'dielectric' | 'semi' | 'dry'.
  dielectric  real glass, glaze, enamel, lacquer, plastic, screens: KHR specular 1.0 (glTF default = IOR 1.5), never lowered
  semi        natural sheen (wax, oil, skin, hair, leaf, paint) and soft goods (rubber, silicone): capped at 0.5
  dry         wood, stone, cloth, hide and anything unnamed: 0.3 (owner 11 Dec)"""
import json, os, re
_W = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'material_words.json')))
METAL, SOFT, DIELECTRIC, DRY, SEMI = (re.compile(_W[k], re.I) for k in ('metal', 'soft', 'dielectric', 'dry', 'semi'))
SPEC = {'dielectric': 1.0, 'semi': 0.5, 'dry': 0.3}   # highest KHR specularFactor each class keeps
# white_ok (15 Dec): pale on purpose (white paint, pale stone, chalk, salt, bone...), so the albedo rule leaves it alone.
# Not a specular class: it sits beside classify(). Plastic is not in it: a white plastic is named white (see the note).
WHITE_OK = re.compile(_W['white_ok'], re.I)
WHITE_BRIGHT_OK = re.compile(_W['white_bright_ok'], re.I)   # light sources and snow: no WHITE_OK_MAX ceiling
def white_ok(name): return bool(WHITE_OK.search(name or ''))
def classify(name, metallic=0.0):
  name = name or ''
  if metallic >= 0.5 and METAL.search(name): return 'metal'
  if SOFT.search(name): return 'semi'   # 'torch rubber plastic': a rubber overmould reads soft, not like hard plastic
  if DIELECTRIC.search(name): return 'dielectric'
  if DRY.search(name): return 'dry'
  if SEMI.search(name): return 'semi'
  return 'dry'
