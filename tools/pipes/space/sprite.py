"""Sky billboards for the game (19 Dec, game build asked for alpha versions of the judged nebula/galaxy/comet images).
Renderers run with SPRITE=1 draw the same object with no field stars, no sky floor and no sensor grain, so the frame is
pure object light on black. to_rgba turns that into a straight-alpha RGBA PNG:
  alpha = brightest channel (the object's own light; black sky = 0), colour = rgb / alpha (straight, not premultiplied).
Drawn with normal alpha blending over the game's own star sky it gives exactly the render on black, and bright gas
hides the stars behind it the way the photo's stretch does. The outer EDGE fraction fades to 0 so halo wings never
show the billboard's square edge.
   python3 sprite.py IN.png OUT.png     (or call to_rgba(uint8 HxWx3))"""
import sys, numpy as np

EDGE = 0.08

def to_rgba(rgb, edge=EDGE):
  a = rgb.astype(np.float32) / 255.0
  al = a.max(-1)
  H, W = al.shape
  y = np.minimum(np.arange(H), np.arange(H)[::-1]) / max(1, edge * H); x = np.minimum(np.arange(W), np.arange(W)[::-1]) / max(1, edge * W)
  f = np.clip(np.minimum(y[:, None], x[None, :]), 0, 1); f = f * f * (3 - 2 * f)          # smoothstep fade at the frame edge
  al = al * f
  col = np.where(al[..., None] > 1e-4, a * f[..., None] / np.maximum(al[..., None], 1e-4), 0)
  return np.concatenate([np.clip(col, 0, 1), al[..., None]], -1).__mul__(255).round().astype(np.uint8)

if __name__ == '__main__':
  from PIL import Image
  Image.fromarray(to_rgba(np.asarray(Image.open(sys.argv[1]).convert('RGB'))), 'RGBA').save(sys.argv[2])
