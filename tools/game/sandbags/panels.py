"""Creases, seams, stains and frayed hems of the sculpted sacks (picture first, then 3D), flattened to the shape of a cloth panel, for the calculated sacks to wear.
python panels.py <out.webp> <sack.glb:face> x 8   the first two from the tied sack, whose neck comes to lie at +x. One 2048 square, four rows of two.
red, green = slope along the panel's length and width; blue = lighter or darker than the cloth around"""
import sys, numpy as np, trimesh
from PIL import Image
from trimesh.ray.ray_pyembree import RayMeshIntersector
from scipy.ndimage import gaussian_filter as G, gaussian_filter1d as G1
W, H = 1024, 512
def faces(f, tied):
    s = trimesh.load(f, process=False); m = s.to_geometry() if hasattr(s, 'to_geometry') else s; V = np.asarray(m.vertices, float); c = V.mean(0); w, E = np.linalg.eigh(np.cov((V - c).T)); E = E[:, ::-1].copy()
    if np.linalg.det(E) < 0: E[:, 2] *= -1
    V = (V - c) @ E; turn = lambda t: np.c_[V[:, 0] * np.cos(t) + V[:, 1] * np.sin(t), V[:, 1] * np.cos(t) - V[:, 0] * np.sin(t)]; V[:, :2] = turn(min(np.radians(np.arange(-45, 45)), key=lambda t: np.prod(np.ptp(turn(t), 0)))); V = V if np.ptp(V[:, 0]) > np.ptp(V[:, 1]) else V[:, [1, 0, 2]] * [1, -1, 1]; size = np.ptp(V, 0)
    if tied:
        ends = [np.ptp(V[np.abs(V[:, 0] - (V[:, 0].min() if k < 0 else V[:, 0].max()) + k * size[0] * .12) < size[0] * .02][:, 1]) for k in (-1, 1)]
        if ends[0] < ends[1]: V[:, :2] *= -1
    t = trimesh.Trimesh(V, m.faces, process=False); hit = RayMeshIntersector(t); uv = m.visual.uv; img = np.asarray(m.visual.material.baseColorTexture.convert('RGB')); vn = t.vertex_normals; out = []
    def cast(x, y, side):
        O = np.c_[x.ravel(), y.ravel(), np.full(x.size, side * size[2])]; loc, ray, tri = hit.intersects_location(O, np.tile([0, 0, -side], (len(O), 1)).astype(float), multiple_hits=False); return loc, ray, tri
    for side in (1, -1):
        wide = lambda x: np.ptp(V[np.abs(V[:, 0] - x) < size[0] * .02][:, 1]); X0, X1 = V[:, 0].min() + size[0] * .03, V[:, 0].max() - size[0] * .03
        while tied and wide(X1) < size[1] * .45: X1 -= size[0] * .01
        y0, y1 = np.percentile(V[:, 1], [2, 98]); xx, yy = np.meshgrid(X0 + (np.arange(W) + .5) / W * (X1 - X0), y0 + (np.arange(H) + .5) / H * (y1 - y0))
        loc, ray, tri = cast(xx, yy, side); bc = trimesh.triangles.points_to_barycentric(t.triangles[tri], loc); bc = np.nan_to_num(np.clip(bc, 0, 1)); n = (vn[t.faces[tri]] * bc[..., None]).sum(1); q = (uv[t.faces[tri]] * bc[..., None]).sum(1); iy = np.clip(((1 - q[:, 1]) * img.shape[0]).astype(int), 0, img.shape[0] - 1); ix = np.clip((q[:, 0] * img.shape[1]).astype(int), 0, img.shape[1] - 1)
        A = np.zeros((H * W, 3), 'f4'); ok = np.zeros(H * W, 'f4'); nz = np.maximum(n[:, 2] * side, .25); A[ray, 0] = np.clip(-n[:, 0] / nz, -2, 2); A[ray, 1] = np.clip(-n[:, 1] / nz, -2, 2); A[ray, 2] = np.log(img[iy, ix].astype('f4') @ [.3, .6, .1] + 4); ok[ray] = 1; A = A.reshape(H, W, 3); ok = ok.reshape(H, W); print(f, side, 'covered', round(float(ok.mean()), 3), flush=True)
        for k, s in ((0, 45), (1, 45), (2, 90)):
            low = G(A[..., k] * ok, s) / (G(ok, s) + 1e-4); A[..., k] = np.where(ok > 0, A[..., k], low) - low
            edge = np.minimum(ok, np.clip(G(ok, 5) * 2 - 1, 0, 1)); A[..., k] = G(A[..., k], .7) * edge
        out.append(np.dstack([np.clip(.5 + A[..., 0] * .4, 0, 1), np.clip(.5 + A[..., 1] * .4, 0, 1), np.clip(.5 + A[..., 2] * .6, 0, 1)]))
    return out
if __name__ == '__main__':
    got = {}; cells = []
    for a in sys.argv[2:10]:  # file:0 or file:1, which face; eight cells, the first two with the neck
        f, k = a.rsplit(':', 1); got.setdefault(f, None); got[f] = faces(f, len(cells) < 2) if got[f] is None else got[f]; cells.append(got[f][int(k)])
    Image.fromarray((np.vstack([np.hstack(cells[i:i + 2]) for i in (0, 2, 4, 6)]) * 255).astype('u1')).save(sys.argv[1], quality=88, method=4)
