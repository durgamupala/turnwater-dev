import json; from sounds import LANGS, sound
for l in LANGS:
    o = {}
    for r in open(f'say/{l}.txt', encoding='utf8'):
        a, p = r.rstrip('\n').split(': ', 1); o[a] = [[w.strip(), sound(w.strip(), l)] for w in p.split('|')]
    json.dump(o, open(f'web/say_{l}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    seen = {}; [seen.setdefault(s.replace(' ', ''), set()).add(a) for a, v in o.items() for w, s in v]; print(l, 'same sounds, two acts:', {k: v for k, v in seen.items() if len(v) > 1 or len(k) < 2})
