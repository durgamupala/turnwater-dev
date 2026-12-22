# Bake a colour tint into the base-colour image(s) of a material. A MULTIPLY node is lost in glTF export (and a
# baseColorFactor > 1 is dropped), so tinted thatch shipped as the raw grey scan (found 11 Dec, roundhouse/longhouse).
# The tint is applied in linear space to a copy of each sRGB image feeding the material; the copy is packed.
import bpy, numpy as np
def bake(m, rgb):
  for n in m.node_tree.nodes:
    if n.type != 'TEX_IMAGE' or not n.image or n.image.colorspace_settings.name != 'sRGB': continue
    src = n.image; key = '%s_t%.2f_%.2f_%.2f' % (src.name, *rgb)
    im = bpy.data.images.get(key)
    if im is None:
      w, h = src.size; px = np.empty(w * h * 4, np.float32); src.pixels.foreach_get(px); px = px.reshape(-1, 4)
      c = px[:, :3]; lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4) * np.array(rgb, np.float32)
      lin = np.clip(lin, 0, 1); px[:, :3] = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
      im = bpy.data.images.new(key, w, h, alpha=True); im.pixels.foreach_set(px.ravel()); im.file_format = 'PNG'; im.pack()
    n.image = im
  return m
