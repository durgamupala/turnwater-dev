"""Before a language is recorded: its words and how long they take to read, so that the captions are in the right language already. words_only.py (pick.py writes over it)"""
import json, os, re, uroman, make
ur = uroman.Uroman(); D = make.H + '/../../game/public/inch/talk'
for l in make.LANGS:
    if os.path.exists(f'{D}/{l}.mp3'): continue
    T = make.rd(l); o = {k: dict(t=s, d=round(.5 + len(re.sub('[^a-z0-9]', '', ur.romanize_string(s).lower())) / 12, 2)) for k, s in T.items()}
    for i, w in enumerate(re.split('[,，、،]', T['S3.adam.10'])): o[f'S3.adam.{11 + i}'] = dict(t=w.strip(' .。।'), d=.6)
    json.dump(o, open(f'{D}/{l}.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':')); print(l, len(o))
