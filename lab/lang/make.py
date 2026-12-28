"""Everything the languages need, from text/en.txt and its translations (one line each, the same line number).
   make.py check            are all lines there, with their {n}
   make.py jobs LANG...     what must be spoken: /tmp/vox/jobs.json
   make.py again            two more takes of the doubtful lines, into jobs.json and jobs_maya.json
   make.py pack             game/public/lang/<code>.json (the words, and the mouths out of voices.json, see voices.py)
The teller (who) reads the story pages and the play instructions; the people keep their approved voices."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); rd = lambda l: open(f'{H}/text/{l}.txt', encoding='utf8').read().rstrip('\n').split('\n')
LANGS = ['en', 'ar', 'zh', 'es', 'fr', 'pt', 'hi', 'bn', 'mr', 'te', 'ta', 'gu']; EN = rd('en'); L = lambda who: json.load(open(H + '/lines.json'))[who].split()
# the same as slug() in game/src/ui/lang.ts and the names in data-say in game/foot.html
slug = lambda s: '_'.join(re.sub('[^a-z ]', '', s.lower()).split(' ')[:8])
# what stands as a heading on the page must be said when it is only heard
HEAD = {'Tap to stop their bullets. Tap again to send them back.': 'Your hand', 'Tap to fire. Slide to aim, let go to fire.': 'Your gun'}
def said(l, s):
    """the words as they are spoken in this language; the quotation marks of buttons are not heard"""
    t = dict(zip(EN, rd(l))); stop = {'zh': '。', 'hi': '। ', 'bn': '। '}.get(l, '. '); return re.sub('[‘’«»“”"]', '', (t[HEAD[s]] + stop if s in HEAD else '') + t[s]) if l not in ('en', 'fr') or s in HEAD or '‘' in t[s] else t[s]
def who():
    """who says which line: {hero: {hang: 'Not today.', ...}, ..., teller: {t1: ...}}; the people's lines stand in en.txt in the order of lines.json"""
    out = {}; at = EN.index('Not today.')
    for w in ('hero', 'cellar', 'bram', 'pia', 'tove'):
        out[w] = {}
        for k in L(w): out[w][k] = EN[at]; at += 1
    assert at == len(EN), (at, len(EN)); out['teller'] = {slug(s): s for s in TELL}; assert len(out['teller']) == len(TELL); return out
P = ['You live here with your sister Pia. She is ten.', 'This morning, soldiers came into your street.', 'You can stop a bullet in the air with your hand. You do not know why.', 'Drive the soldiers out of your street.', 'Get bread for Pia at Bram’s bakery.', 'Be home before dark.',
     'Tap to stop their bullets. Tap again to send them back.', 'Tap to fire. Slide to aim, let go to fire.']
TELL = P + [s for s in EN[EN.index('You stopped the shell. Tap Send to throw it back.'):EN.index('When the hand glows, tap it: it stops their bullets. Tap again to send them back.') + 1] if s[-1] in '.!' and s not in ('It would have hit your kitchen.', 'There is no food left at home.', 'There is no other food for Pia.', 'It is the only food you have.', 'You want to thank him for the bread.', 'It stood there yesterday.', 'Nobody but you remembers the bakery.', 'Your sister Pia hides in the cellar next door.', 'What you hold while you sleep stays with you.')] + ['Left thumb to walk. Right thumb to look around.', 'What you hold while you sleep is still there in the morning.']
MAYA = ('bn', 'mr', 'te', 'ta', 'gu')  # spoken by say_maya.py, the others by say_cb.py
REF = {'hero': 'hero', 'cellar': 'pia', 'bram': 'bram', 'pia': 'pia', 'tove': 'tove', 'teller': 'teller'}
if __name__ == '__main__':
    W = who()
    if sys.argv[1] == 'check':
        for l in LANGS:
            if not os.path.exists(f'{H}/text/{l}.txt'): print(l, 'missing'); continue
            t = rd(l); bad = [i + 1 for i, (a, b) in enumerate(zip(EN, t)) if a.count('{n}') != b.count('{n}') or not b.strip() or b != b.strip()]; print(l, len(t), 'ok' if len(t) == len(EN) and not bad else ('BAD', bad))
        print({k: len(v) for k, v in W.items()}, sum(len(v) for v in W.values()))
    if sys.argv[1] == 'jobs':
        jobs = []
        for l in sys.argv[2:]:
            t = rd(l); os.makedirs(f'/tmp/vox/raw/{l}', exist_ok=True)
            for w in ('bram', 'hero', 'pia', 'cellar', 'tove', 'teller'):
                if l == 'en' and w != 'teller': continue
                for k, s in W[w].items(): jobs.append(dict(lang=l, ref=f'/tmp/vox/ref/{REF[w]}.wav', text=said(l, s), out=f'/tmp/vox/raw/{l}/{w}_{k}_1.wav', ex=.5 if w != 'teller' else .4, cfg=.4, temp=.7) if l not in MAYA else dict(lang=l, ref=f'/tmp/vox/ref/{REF[w]}.wav', text=said(l, s), out=f'/tmp/vox/raw/{l}/{w}_{k}_1.wav', mode='spk', seed=1))
        json.dump(jobs, open('/tmp/vox/jobs.json', 'w'), ensure_ascii=False); print(len(jobs))
    if sys.argv[1] == 'again':  # another take of what voices.py doubted, a little calmer and from another seed
        J, M = [], []
        for a in json.load(open('/tmp/vox/again.json')):
            w, k, l = a['who'], a['id'], a['lang']; left = [n for n in range(2, 5) if not os.path.exists(f'/tmp/vox/raw/{l}/{w}_{k}_{n}.wav')]
            for n in left[:2]:
                j = dict(lang=l, ref=f'/tmp/vox/ref/{REF[w]}.wav', text=said(l, W[w][k]), out=f'/tmp/vox/raw/{l}/{w}_{k}_{n}.wav', seed=n * 11)
                (M if l in MAYA else J).append({**j, 'mode': 'spk', 'temp': .8} if l in MAYA else {**j, 'ex': .45 if w != 'teller' else .4, 'cfg': [.3, .5, .2][n % 3], 'temp': .6})
        json.dump(M, open('/tmp/vox/jobs_maya.json', 'w'), ensure_ascii=False); print(len(M), 'for Maya')
        json.dump(J, open('/tmp/vox/jobs.json', 'w'), ensure_ascii=False); print(len(J))
    if sys.argv[1] == 'pack':
        O = os.path.join(H, '../../game/public/lang'); os.makedirs(O, exist_ok=True)
        for l in LANGS[1:]:
            f = f'{H}/mouths/{l}.json'; v = json.load(open(f)) if os.path.exists(f) else {}
            json.dump(dict(t=dict(zip(EN, rd(l))), v=v), open(f'{O}/{l}.json', 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':')); print(l, os.path.getsize(f'{O}/{l}.json') // 1000, 'KB', {k: len(x) for k, x in v.items()})
