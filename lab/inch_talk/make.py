"""The talk of An Inch (S1 to S7), from text/<code>.txt: one line each, NAME|words, the same names in all twelve.
   make.py check           are all names there in every language
   make.py jobs LANG...    first takes: /tmp/vox/jobs_cb.json (Chatterbox) and jobs_maya.json (Maya 2 Native). English gets two takes of a short line at once, the others one: pick.py says which need more
   make.py again           two more takes of what pick.py doubted (/tmp/vox/again*.json)
Then say_cb.py / say_maya.py speak them, pick.py listens and packs. Voices: ref/<voice>.wav, all invented, nobody's real voice."""
import glob, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); V = '/tmp/vox'
LANGS = ['en', 'ar', 'zh', 'es', 'fr', 'pt', 'hi', 'bn', 'mr', 'te', 'ta', 'gu']; MAYA = ('hi', 'bn', 'mr', 'te', 'ta', 'gu')  # Hindi too: Chatterbox mumbled in it
rd = lambda l: dict(x.split('|', 1) for x in open(f'{H}/text/{l}.txt', encoding='utf8').read().strip().split('\n'))
who = lambda k: k.split('.')[1].replace('letter', 'you')  # you read it to yourself
# how each one talks: feeling, how closely the pace of the sample is followed
STYLE = {'nora': (.5, .45), 'theo': (.52, .45), 'maia': (.55, .45), 'adam': (.35, .45), 'jonas': (.4, .4), 'you': (.42, .4), 'brandt': (.7, .35), 'ladder1': (.65, .4), 'ladder2': (.6, .4)}
short = lambda s: len(re.sub(r'\W', '', s)) < 16
def said(s): return re.sub('[«»“”"]', '', s)
def job(l, k, s, n):
    j = dict(lang=l, ref=f'{V}/ref/{who(k)}.wav', text=said(s), out=f'{V}/raw/{l}/{k}_{n}.wav', seed=n * 11 + len(k)); ex, cfg = STYLE.get(who(k), (.5, .4))
    return {**j, 'mode': 'spk', 'temp': .9 if n < 3 else .8} if l in MAYA else {**j, 'ex': ex if n < 3 else ex * .75, 'cfg': cfg if n < 3 else .5, 'temp': .7 if n < 3 else .6}  # calmer when the first ones mumbled
if __name__ == '__main__':
    what, L = sys.argv[1], sys.argv[2:]; E = rd('en')
    if what == 'check':
        for l in LANGS: t = rd(l); print(l, len(t), 'ok' if list(t) == list(E) and all(v and v == v.strip() for v in t.values()) else 'BAD')
    J = []
    if what == 'jobs':
        for l in L: os.makedirs(f'{V}/raw/{l}', exist_ok=True); J += [job(l, k, s, n) for k, s in rd(l).items() for n in ((1, 2) if l == 'en' and short(s) else (1,))]
    if what == 'again':
        for f in glob.glob(f'{V}/again*.json'):
            for l, k in json.load(open(f)):
                have = [n for n in range(1, 9) if os.path.exists(f'{V}/raw/{l}/{k}_{n}.wav')]; J += [job(l, k, rd(l)[k], n) for n in range(1, 9) if n not in have][:2]
    if what in ('jobs', 'again'):
        M = [j for j in J if j['lang'] in MAYA]; C = sorted((j for j in J if j['lang'] not in MAYA), key=lambda j: (LANGS.index(j['lang']), j['ref'])); json.dump(M, open(f'{V}/jobs_maya.json', 'w'), ensure_ascii=False); json.dump(C, open(f'{V}/jobs_cb.json', 'w'), ensure_ascii=False); print(len(C), 'for Chatterbox', len(M), 'for Maya')
