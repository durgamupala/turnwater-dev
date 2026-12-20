# Flat roughness (0.72) inside the headband mask: the skin roughness map carries the old print's edges as sheen stripes.
#   python3 band_rough.py ROUGH_IN.png BAND_MASK.png ROUGH_OUT.png
import sys
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
r = Image.open(sys.argv[1]).convert('RGB'); W, H = r.size
m = np.asarray(Image.open(sys.argv[2]).resize((W, H), Image.BILINEAR).filter(ImageFilter.MaxFilter(5))).astype(np.float32)[..., None] / 255
a = np.asarray(r).astype(np.float32) * (1 - m) + np.array([0, 0.72 * 255, 0], np.float32) * m
Image.fromarray(a.astype(np.uint8)).save(sys.argv[3])
