"""Maya 2 Native with its own engine on a graphics card, twelve lines at once: say_maya_gpu.py JOBS.json"""
import sys, os, json, time, soundfile as sf
from concurrent.futures import ThreadPoolExecutor
from maya3 import Maya3TTS
J = [j for j in json.load(open(sys.argv[1])) if not os.path.exists(j['out'])]; tts = Maya3TTS.from_pretrained('maya-research/maya2-native', max_seats=16); print('loaded', len(J), flush=True)
for r in sorted({j['ref'] for j in J}): tts.register_voice(os.path.basename(r)[:-4] + '_inch', ref_audio=r, mode='spk')
def one(j):
    try:
        t = time.time(); w = tts.generate(j['text'], lang=j['lang'], voice=os.path.basename(j['ref'])[:-4] + '_inch', seed=j['seed'])
        if len(w) < 4000: raise ValueError('nothing said')
        sf.write(j['out'] + '.tmp.wav', w, 24000); os.rename(j['out'] + '.tmp.wav', j['out']); print('took', round(time.time() - t, 1), j['out'], flush=True)
    except Exception as e: print('BAD', j['out'], repr(e)[:200], flush=True)
with ThreadPoolExecutor(12) as p: list(p.map(one, J))
tts.close(); os._exit(0)
