"""the recordings: get.py 77_03 80_03 ... writes them to e/. Without names it takes all that moves.py uses.
CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu), as glb by huggingface.co/datasets/codepawl/cmu-mocap-glb.
Free in products; the raw recordings must not be sold on, so they are not kept here."""
import json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor as T
import os
if not os.path.exists('meta.jsonl'): subprocess.run(['curl','-sLo','meta.jsonl','https://huggingface.co/datasets/codepawl/cmu-mocap-glb/resolve/main/metadata.jsonl'])
os.makedirs('e',exist_ok=True)
L={x['id'].split('-')[0]:x for x in map(json.loads,open('meta.jsonl'))}
def g(k): x=L[k];return k,subprocess.run(['curl','-sL','--retry','3','-m','120','-o',f'e/{k}.glb','https://huggingface.co/datasets/codepawl/cmu-mocap-glb/resolve/main/'+x['files']['engine']]).returncode,x['title'],x['seconds']
with T(6) as p:
    for r in p.map(g,sys.argv[1:] or '77_03 77_09 77_18 77_02 80_03 79_96 139_10 139_16 139_02 09_01 09_04 16_35 90_18 127_05 22_12 113_24 40_10'.split()): print(r)
