"""Fetch CC0 Freesound clips from the FSD50K mirror on huggingface.co (datasets/Fhrozen/FSD50k), one licence check per row.
    python3 steps_fetch_fsd.py ID [ID...]     -> /tmp/stp/fsd/clips/<id>.wav, /tmp/stp/fsd/meta.json
Needs labels/{dev,eval}.csv and metadata/{dev,eval}_clips_info_FSD50K.json from the same repo in /tmp/stp/fsd/ (fetched if missing).
A clip is kept only if its FSD50K licence field is CC0 (http://creativecommons.org/publicdomain/zero/1.0/)."""
import sys, os, json, csv, subprocess
D = '/tmp/stp/fsd'; B = 'https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/'
os.makedirs(D + '/clips', exist_ok=True)
def get(path, out):
    if not os.path.exists(out): subprocess.run(['curl', '-s', '-L', '--fail', '--max-time', '300', '-o', out, B + path], check=True)
for p in ('labels/dev.csv', 'labels/eval.csv', 'metadata/dev_clips_info_FSD50K.json', 'metadata/eval_clips_info_FSD50K.json'): get(p, f'{D}/{os.path.basename(p)}')
info = {**json.load(open(f'{D}/dev_clips_info_FSD50K.json')), **json.load(open(f'{D}/eval_clips_info_FSD50K.json'))}
split = {}
for f, sp in (('dev.csv', 'dev'), ('eval.csv', 'eval')):
    for r in csv.DictReader(open(f'{D}/{f}')): split[r['fname']] = (sp, r['labels'])
mp = f'{D}/meta.json'; meta = json.load(open(mp)) if os.path.exists(mp) else {}
for i in sys.argv[1:]:
    v = info[i]; sp, labels = split[i]
    if v['license'] != 'http://creativecommons.org/publicdomain/zero/1.0/': print(i, 'SKIP licence', v['license']); continue
    try: get(f'clips/{sp}/{i}.wav', f'{D}/clips/{i}.wav')
    except subprocess.CalledProcessError: print(i, 'SKIP not in mirror'); continue
    meta[i] = dict(title=v['title'], author=v['uploader'], freesound_id=int(i), url=f'https://freesound.org/s/{i}/', licence='CC0 1.0',
                   via='https://huggingface.co/datasets/Fhrozen/FSD50k (FSD50K, clips/' + sp + f'/{i}.wav)', labels=labels, description=v['description'][:200])
    print(i, v['uploader'], '|', v['title'])
json.dump(meta, open(mp, 'w'), indent=1)
