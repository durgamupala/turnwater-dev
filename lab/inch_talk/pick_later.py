"""Judges, trims and packs the lines after S7: pick_later.py LANG -> public/inch/talk/later/<LANG>.mp3/.json. Words without a take go in as words. What is said comes from later/lines.json (later/later.py gathers it)."""
import sys, os, json, glob, re, numpy as np, librosa
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'later')); import later, make, pick
l = sys.argv[1]; ALL = json.load(open(later.H + 'lines.json')); OUT = pick.OUT + '/later'; os.makedirs(OUT, exist_ok=True)
make.who = lambda k: later.ref(ALL[k]['who'])
radio = lambda k: later.ref(ALL[k]['who']) == 'nora' and re.match(r'S(10|14|15|20)\.', k) is not None
ONE = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); TEN = 'twenty thirty forty fifty sixty seventy eighty ninety'.split()
say = lambda n: ONE[n] if n < 20 else TEN[n // 10 - 2] + ('' if n % 10 == 0 else ' ' + ONE[n % 10]) if n < 100 else ONE[n // 100] + ' hundred' + ('' if n % 100 == 0 else ' and ' + say(n % 100)) if n < 1000 else str(n)
class Num(dict):
    def get(self, n, d=None): return say(n)
if l == 'en': pick.nums['en'] = Num({i: say(i) for i in range(1, 11)})
cand = {}; out = {}; blob = b''; poor = []; again = []
for k, v in ALL.items():
    s = v.get(l)
    if not s: continue
    cand[k] = [(pick.judge(f, l, k, make.said(s).replace('’', "'")), f) for f in sorted(glob.glob(f'{pick.V}/raw/later_{l}/{k}_[0-9].wav'))]
mid = np.median([j['pace'] for c in cand.values() for j, _ in c] or [12])
for k, c in cand.items():
    s = ALL[k][l]; out[k] = dict(t=s, d=round(.5 + len(pick.rom(s)) / mid, 2))
    if not c: continue
    j, f = max(c, key=lambda q: 2 * q[0]['ok'] + q[0]['sim'])
    if j['ok'] < .8 or j['sim'] < .55: again.append([l, k]); poor.append(f"{k} ok {j['ok']} voice {j['sim']} [{s}] heard [{j['said']}]")
    if j['ok'] < .45: continue
    x, _ = librosa.load(f, sr=24000); x = x[int(j['beg'] * 24000):int(j['cut'] * 24000)]
    b, d, e = pick.finish(x, slow=float(np.clip(1.25 * mid / max(j['pace'], 1), .86, 1)), on_radio=radio(k)); out[k].update(a=len(blob), n=len(b), d=d, e=e); blob += b
open(f'{OUT}/{l}.mp3', 'wb').write(blob); json.dump(out, open(f'{OUT}/{l}.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':')); json.dump(again, open(f'{pick.V}/again_later_{l}.json', 'w'))
print(f'{l}: {sum("a" in v for v in out.values())} of {len(out)} with sound, {len(poor)} doubtful, {len(blob) // 1000} KB'); print('\n'.join('   ' + p for p in poor))
