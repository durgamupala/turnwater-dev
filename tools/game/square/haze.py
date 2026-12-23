# haze by depth in display colours, then the grade: brighter middle, clean lights
import sys, numpy as np; from PIL import Image
LOOK = {'eve': ((1.0, .79, .55), 130, 30, .80, 1.42), 'dawn': ((.93, .92, .88), 190, 34, .62, 1.38)}
def haze(png, light):
    im = np.asarray(Image.open(png + '.png').convert('RGB'), np.float32) / 255; z = np.load(png + '.npy'); z = z if z.ndim == 2 else z[..., 0]
    col, far, near, k, g = LOOK[light]; im = 1 - (1 - im) ** g if g else im; im = im * im * (3 - 2 * im) * .55 + im * .45
    f = k * (1 - np.exp(-np.maximum(0, z - near) / far))[..., None]; f = np.where(z[..., None] > 9e3, k * .55, f); return im * (1 - f) + np.array(col, np.float32) * f
if __name__ == '__main__': Image.fromarray((haze(sys.argv[1], sys.argv[2]).clip(0, 1) * 255).astype(np.uint8)).save(sys.argv[3])
