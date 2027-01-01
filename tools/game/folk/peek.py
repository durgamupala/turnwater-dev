"""peek.py OUT.png FILE.json... : the parts of a figure from the front, each in its own colour, its back faces in pink: shows where layers cut through each other"""
import json, sys, numpy as np; from numba import njit; from PIL import Image
@njit
def draw(T, N, c, im, z, H, Wd, k, x0, y1, sg):
    for t in range(len(T)):
        X = (T[t, :, 0] * sg - x0) * k; Y = (y1 - T[t, :, 1]) * k; Z = T[t, :, 2] * sg; de = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])
        if abs(de) < 1e-9: continue
        for i in range(max(0, int(Y.min())), min(H, int(Y.max()) + 2)):
            for j in range(max(0, int(X.min())), min(Wd, int(X.max()) + 2)):
                b = ((j - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (i - Y[0])) / de; g = ((X[1] - X[0]) * (i - Y[0]) - (j - X[0]) * (Y[1] - Y[0])) / de
                if b < 0 or g < 0 or b + g > 1: continue
                d = Z[0] + b * (Z[1] - Z[0]) + g * (Z[2] - Z[0])
                if d > z[i, j]: z[i, j] = d; f = N[t, 2] * sg; im[i, j] = c[t] * (.35 + .65 * max(0., f)) if f > 0 else np.array([255., 60., 200.])
C = np.array([[230, 190, 160], [200, 160, 130], [90, 90, 255], [240, 240, 220], [60, 160, 60], [200, 170, 60], [70, 110, 190], [150, 90, 60], [120, 120, 120], [60, 190, 190], [250, 130, 40]], float); out = []
for f in sys.argv[2:]:
    d = json.load(open(f)); T, c = [], []
    for i, q in enumerate(d): P = np.array(q['P']).reshape(-1, 3); F = np.array(q['I']).reshape(-1, 3); T.append(P[F]); c.append(np.tile(C[i % 11], (len(F), 1)))
    T = np.concatenate(T); c = np.concatenate(c); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    im = np.full((760, 520, 3), 30.); z = np.full((760, 520), -9.); draw(T, N, c, im, z, 760, 520, 800., -.325, 1.62, 1.); out.append(im)
Image.fromarray(np.concatenate(out, 1).clip(0, 255).astype('u1')).save(sys.argv[1])
