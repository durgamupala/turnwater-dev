# the four-in-the-morning grade: blue mist by depth, a mist that lies on the grass, pink where the sun will come; the remembered bakery is warmer than the morning
import sys, numpy as np; from PIL import Image, ImageFilter
def look(p, mem=False, near=0):   # near = how much further away the eye stands than at Bram's plot
    im = np.asarray(Image.open(p + '.png').convert('RGB'), np.float32) / 255; z = np.load(p + '.npy'); z = z if z.ndim == 2 else z[..., 0]; z = np.where(z > 9e3, z, z - near); H, W = z.shape; v, u = np.mgrid[0:H, 0:W].astype(np.float32); v /= H; u /= W; sky = np.asarray(Image.fromarray(((z > 9e3) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    top, low, pink = [np.array(c, np.float32) for c in ((.16, .25, .46), (.62, .60, .66), (1.0, .66, .50))]; k = np.clip(v / .56, 0, 1)[..., None] ** 1.3; g = np.exp(-(((u - .78) / .5) ** 2 + ((v - .56) / .16) ** 2))[..., None]; s = top * (1 - k) + low * k; s = s * (1 - .75 * g) + pink * .75 * g
    lum = im.mean(-1, keepdims=True); im = im + (lum * .15)  # a little air
    f = .72 * (1 - np.exp(-np.maximum(0, z - 14) / 60))[..., None]; hz = low * (1 - .6 * g) + pink * .6 * g; out = np.where(sky[..., None], s, im * (1 - f) + hz * f)
    m = np.exp(-((v - .585) / .035) ** 2) * np.clip((z - 11) / 14, 0, 1) * (.6 + .4 * np.sin(u * 9 + 1) * np.sin(u * 23)); m = np.where(sky, 0, m)[..., None] * .55; out = out * (1 - m) + (low * 1.05) * m
    b = np.asarray(Image.fromarray(((np.maximum(0, out - .72) / .28).clip(0, 1) * np.where(sky[..., None], 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(W / 90)).resize((W, H)), np.float32) / 255; out = 1 - (1 - out.clip(0, 1)) * (1 - b * np.array((1, .72, .42), np.float32) * .6)
    if mem: l = out.mean(-1, keepdims=True); out = (l + (out - l) * 1.1) * np.array((1.18, .98, .74), np.float32) + np.array((.05, .025, 0), np.float32)
    out = out.clip(0, 1); out = out * .6 + (out * out * (3 - 2 * out)) * .4; return out.clip(0, 1)
if __name__ == '__main__': Image.fromarray((look(sys.argv[1], 'mem' in sys.argv) * 255).astype(np.uint8)).save(sys.argv[2])
