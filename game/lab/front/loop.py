# The title page's film as a seamless loop: python3 lab/front/loop.py FRAMES_DIR OUT_DIR   (the last second melts into the first)
import sys, glob, subprocess, numpy as np
from PIL import Image
d, out = sys.argv[1:3]; F = sorted(glob.glob(d + '/*.jpg')); X = 30; N = len(F) - X; g = lambda i: np.asarray(Image.open(F[i]).convert('RGB'), np.float32)
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1280x720', '-r', '30', '-i', '-', '-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-preset', 'slow', '-crf', '25', '-maxrate', '3M', '-bufsize', '6M', '-movflags', '+faststart', '-an', out + '/title.mp4'], stdin=subprocess.PIPE)
for i in range(N):
    a = g(i)
    if i < X: k = i / X; a = a * k + g(N + i) * (1 - k)
    a = a.clip(0, 255).astype(np.uint8); p.stdin.write(a.tobytes())
    if i == 0: Image.fromarray(a).save(out + '/title.webp', quality=82, method=6)
p.stdin.close(); assert p.wait() == 0
