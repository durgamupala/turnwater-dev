"""The brown paper's own creases: python paper.py <kraft picture> <depth.onnx> <folder with given_col.png, given_nor.png>   puts the paper in their free corner; also paper_col.png (its shading mostly taken out), paper_nor.png, paper_h.npy (height, 0 to 1)"""
import sys, numpy as np, onnxruntime as ort
from PIL import Image
from scipy import ndimage as nd
P, NET, OUT = sys.argv[1:4]; N = 1024; im = Image.open(P).convert('RGB'); net = ort.InferenceSession(NET); x = (np.asarray(im.resize((1036, 1036), 3)).astype(np.float32) / 255 - [.485, .456, .406]) / [.229, .224, .225]; d = net.run(None, {net.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze(); d = np.asarray(Image.fromarray(d).resize((N, N), 3)); d = d - nd.gaussian_filter(d, 130); d = (d - np.percentile(d, 1)) / (np.percentile(d, 99) - np.percentile(d, 1)); d = d.clip(0, 1)
a = np.asarray(im.resize((N, N), 3)).astype(np.float32) / 255; l = a.mean(2); shade = nd.gaussian_filter(nd.median_filter(l, 7), 2); col = a * (np.median(shade) / shade)[..., None] ** .5; fib = l - nd.gaussian_filter(l, 2.5)
# the light came from the upper left: a facet that is bright leans that way
s = (shade - nd.gaussian_filter(shade, 60)) * 2.2; gy, gx = np.gradient(d * 60); fy, fx = np.gradient(nd.gaussian_filter(fib, .7) * 5); nx = -(gx * .7 + fx) - s * 1.0; ny = -(gy * .7 + fy) - s * 1.0; n = np.dstack([nx, -ny, np.ones_like(nx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Image.fromarray((col.clip(0, 1) * 255 + .5).astype(np.uint8)).save(OUT + '/paper_col.png'); Image.fromarray(((n + 1) * 127.5 + .5).astype(np.uint8)).save(OUT + '/paper_nor.png'); np.save(OUT + '/paper_h.npy', nd.gaussian_filter(d, 3).astype(np.float32))
for k in ('col', 'nor'): A = Image.open(f'{OUT}/given_{k}.png').convert('RGB'); A.paste(Image.open(f'{OUT}/paper_{k}.png').resize((1278, 768), 3), (0, 1280)); A.save(f'{OUT}/given_{k}.png')
print('height spread', d.std())
