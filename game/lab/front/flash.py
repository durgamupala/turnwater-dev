"""Does the film flash more than three times in any second? python3 lab/front/flash.py FILM.mp4 : counts up-and-down changes of a tenth of full light over more than an eighth of the picture."""
import sys, subprocess, numpy as np
W, H, F = 64, 36, 30
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-vf', f'scale={W}:{H}:flags=area', '-r', str(F), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
A = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3) / 255; L = (np.where(A <= .04045, A / 12.92, ((A + .055) / 1.055) ** 2.4) @ [.2126, .7152, .0722]).reshape(len(A), -1)
n = L.shape[1]; lo = L[0].copy(); hi = L[0].copy(); way = np.zeros(n, int); T = []      # turning points of each little square
for i in range(1, len(L)):
    v = L[i]; up = (v - lo >= .1) & (lo < .8) & (way != 1); dn = (hi - v >= .1) & (v < .8) & (way != -1)
    if up.sum() > n / 8: T.append((i, 1))
    if dn.sum() > n / 8: T.append((i, -1))
    hi = np.where(up, v, np.maximum(hi, v)); lo = np.where(dn, v, np.minimum(lo, v)); way = np.where(up, 1, np.where(dn, -1, way)); lo = np.where(up, v, lo); hi = np.where(dn, v, hi); lo = np.where(way == 1, np.maximum(lo, v * 0 + lo), lo)
worst = max([(sum(1 for t, _ in T if a <= t < a + F), a / F) for a, _ in T], default=(0, 0)); print('big changes of light:', len(T), ' most in one second:', worst[0], 'at %.1f s' % worst[1], ' = %.1f flashes' % (worst[0] / 2), 'OK' if worst[0] <= 6 else 'TOO MANY'); print([round(t / F, 2) for t, _ in T])
