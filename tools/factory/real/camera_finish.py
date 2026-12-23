"""Scene-linear render -> the look of a straight phone/compact photo: metered exposure, filmic shoulder, slight lens
softness and vignette, sensor noise that follows the light level, JPEG. Kept mild on purpose: it must not hide the asset."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def finish(lin, out, ev=0., seed=0, quality=90, phone=0.):
    """phone (0-1): a phone's own mild sharpening and a little more sensor grain; 0 is the finish used so far."""
    rng = np.random.default_rng(seed)
    h, w, _ = lin.shape
    x = np.clip(lin, 0, None).astype('f4')
    lum = x @ np.array([.2126, .7152, .0722], 'f4')
    yy, xx = np.mgrid[0:h, 0:w]
    r2 = ((xx / w - .5) ** 2 + (yy / h - .5) ** 2) * 2
    # centre-weighted log average metered to mid grey, highlights held back like a camera's matrix meter
    wgt = np.exp(-r2 * 2.5)
    key = np.exp((np.log(lum + 1e-4) * wgt).sum() / wgt.sum())
    gain = min(.17 / key, 2.6 / max(np.percentile(lum, 97), 1e-4)) * 2 ** ev
    x *= gain * (1 - .16 * r2)[..., None]
    glow = np.stack([gaussian_filter(np.minimum(x[..., k], 8), w / 90) for k in range(3)], -1)
    x = x * .975 + glow * .025
    x = np.stack([gaussian_filter(x[..., k], .45) for k in range(3)], -1)
    shot = rng.normal(size=x.shape).astype('f4')
    shot = .6 * shot + .8 * np.stack([gaussian_filter(shot[..., k], .7) for k in range(3)], -1)
    if phone:
        x = np.minimum(x, 4.)
        soft = np.stack([gaussian_filter(x[..., k], .9) for k in range(3)], -1)
        x = np.clip(x + .55 * phone * np.clip(x - soft, -.25 * np.minimum(x, soft), .25 * soft), 0, None)
    x = np.clip(x + shot * (1 + .5 * phone) * np.sqrt(np.maximum(x, 0) * 2.2e-4 + 1.2e-6), 0, None)
    y = x * (2.51 * x * .75 + .03) / (x * .75 * (2.43 * x * .75 + .59) + .14) * .75      # filmic shoulder, scaled for mid grey
    y = np.clip(y, 0, 1)
    y = np.where(y <= .0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - .055)
    Image.fromarray((y * 255 + .5).astype('u1')).save(out, quality=quality)
