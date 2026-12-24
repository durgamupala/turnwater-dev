"""Listening copies of the footstep renders: full-range mp3 and phone-voiced wav (HP 350 Hz 24 dB/oct, LP 9 kHz, +6 dB at 3 kHz).
    /tmp/sndqa/venv/bin/python3 tools/audio/steps_export.py RENDER OUTDIR name [name...]"""
import sys, os, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
R, O, names = sys.argv[1], sys.argv[2], sys.argv[3:]; SR = 48000; os.makedirs(O, exist_ok=True)
def peaking(x, f0, g, q=0.9):
    A = 10 ** (g / 40); w = 2 * np.pi * f0 / SR; al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A]); a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return sosfilt(np.concatenate([b / a[0], a / a[0]])[None, :], x, axis=0)
for n in names:
    f = os.path.join(R, n + '.wav'); x, _ = sf.read(f, always_2d=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-c:a', 'libmp3lame', '-b:a', '192k', os.path.join(O, n + '_fullrange.mp3')], check=True)
    y = sosfilt(butter(4, 350, 'highpass', fs=SR, output='sos'), x, axis=0); y = sosfilt(butter(4, 9000, 'lowpass', fs=SR, output='sos'), y, axis=0); y = peaking(y, 3000, 6)
    sf.write(os.path.join(O, n + '_phone.wav'), np.clip(y, -1, 1), SR, subtype='PCM_16')
    print(n)
