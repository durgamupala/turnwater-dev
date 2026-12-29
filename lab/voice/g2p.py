"""words of English, French and Portuguese -> letters by sound (offline, once: espeak-ng inside piper says how a word sounds; only its answers are kept in g2p.json). stdin: lines "lang word" """
import sys, json, re, os, unicodedata
from multiprocessing import Pool
V = {'en': 'en-us', 'fr': 'fr', 'pt': 'pt-br'}
MAP = [('t͡ʃ', 'ch'), ('d͡ʒ', 'J'), ('tʃ', 'ch'), ('dʒ', 'J'), ('eɪ', 'ei'), ('aɪ', 'ai'), ('ɔɪ', 'oi'), ('oʊ', 'ou'), ('aʊ', 'au'), ('ɚ', 'er'), ('ɝ', 'er'), ('ɜ', 'er'), ('ɐ̃ʊ̃', 'aun'), ('ʊ̃', 'un')]
ONE = {'ɑ':'o','æ':'a','ɐ':'a','ʌ':'a','ə':'a','ɔ':'o','ɒ':'o','ɛ':'e','ø':'e','œ':'e','ɪ':'i','ᵻ':'i','ʊ':'u','y':'u','ɨ':'i','ʃ':'sh','ʒ':'j','θ':'th','ð':'d','ŋ':'ng','ɲ':'ny','ʎ':'ly','j':'y','ɥ':'w','ɹ':'r','ʁ':'r','ɾ':'r','ʀ':'r','x':'h','ɡ':'g','ɬ':'l','ɫ':'l','ç':'s','ʔ':'t','χ':'r','β':'b','ɣ':'g'}
LET = {'fr': {'l':'l','d':'d','j':'j','n':'n','s':'s','c':'s','t':'t','m':'m','qu':'k'}}
P = None
def one(a):
    global P
    l, w = a
    if w in LET.get(l, {}): return LET[l][w]
    if P is None:
        from piper.phonemize_espeak import EspeakPhonemizer; P = EspeakPhonemizer()
    s = ' '.join(''.join(x) for x in P.phonemize(V[l], w)); s = unicodedata.normalize('NFC', re.sub(r'\([a-z-]+\)|[ˈˌː\-‿]', '', s))
    s = unicodedata.normalize('NFD', s)
    if l == 'fr': s = re.sub(r'ə$', '', s) if len(s) > 2 else s.replace('ə', 'e')
    if l == 'en': s = s.replace('ɾ', 'd')
    for x, y in MAP: s = s.replace(unicodedata.normalize('NFD', x), y)
    s = re.sub('(.)\u0303', lambda m: ONE.get(m[1], m[1]) + 'n', s); s = ''.join(ONE.get(c, c) for c in s).replace('J', 'j'); s = re.sub(r'n(?=[mn])', '', s); s = re.sub(r'[^a-z]', '', ''.join(c for c in s if not unicodedata.combining(c))); return re.sub(r'(.)\1+', r'\1', s)
if __name__ == '__main__':
    G = json.load(open('g2p.json')) if os.path.exists('g2p.json') else {}
    J = sorted({tuple(r.rstrip('\n').split(' ', 1)) for r in sys.stdin if ' ' in r} - {tuple(k.split(' ', 1)) for k in G})
    with Pool(2) as p: R = p.map(one, J, 200)
    G.update({f'{l} {w}': s for (l, w), s in zip(J, R)}); json.dump(G, open('g2p.json', 'w'), ensure_ascii=False); print(len(J), 'new,', len(G))
