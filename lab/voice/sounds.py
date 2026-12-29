"""Every language written with the same 26 letters and a space, by sound: what the ear writes down and what the game compares."""
import re, unicodedata
LANGS = ['en', 'ar', 'zh', 'es', 'fr', 'pt', 'hi', 'bn', 'mr', 'te', 'ta', 'gu']
LETTERS = ' abcdefghijklmnopqrstuvwxyz'
# the Indian scripts lie in the same order in Unicode, 128 apart: one table for all
BASE = {'hi': 0x900, 'mr': 0x900, 'bn': 0x980, 'gu': 0xA80, 'ta': 0xB80, 'te': 0xC00}
CONS = {0x15:'k',0x16:'kh',0x17:'g',0x18:'gh',0x19:'n',0x1A:'ch',0x1B:'ch',0x1C:'j',0x1D:'jh',0x1E:'n',0x1F:'t',0x20:'th',0x21:'d',0x22:'dh',0x23:'n',0x24:'t',0x25:'th',0x26:'d',0x27:'dh',
        0x28:'n',0x29:'n',0x2A:'p',0x2B:'ph',0x2C:'b',0x2D:'bh',0x2E:'m',0x2F:'y',0x30:'r',0x31:'r',0x32:'l',0x33:'l',0x34:'l',0x35:'v',0x36:'sh',0x37:'sh',0x38:'s',0x39:'h',
        0x58:'k',0x59:'kh',0x5A:'g',0x5B:'z',0x5C:'r',0x5D:'rh',0x5E:'f',0x5F:'y'}
VOW = {0x05:'a',0x06:'a',0x07:'i',0x08:'i',0x09:'u',0x0A:'u',0x0B:'ri',0x0D:'e',0x0E:'e',0x0F:'e',0x10:'ai',0x11:'o',0x12:'o',0x13:'o',0x14:'au',0x60:'ri'}
SIGN = {0x3E:'a',0x3F:'i',0x40:'i',0x41:'u',0x42:'u',0x43:'ri',0x44:'ri',0x45:'e',0x46:'e',0x47:'e',0x48:'ai',0x49:'o',0x4A:'o',0x4B:'o',0x4C:'au',0x56:'ai',0x57:'au'}
AR = dict(zip('ابتثجحخدذرزسشصضطظعغفقكلمنهويىةءأإآؤئپچگڤ',
  ['a','b','t','th','j','h','kh','d','d','r','z','s','sh','s','d','t','z','a','gh','f','q','k','l','m','n','h','w','y','a','a','','a','i','a','w','y','b','ch','g','v']))
AR.update({'َ':'a','ُ':'u','ِ':'i'})
def indic(t, l):
    b, out = BASE[l], []; t = unicodedata.normalize('NFC', t); word_end = lambda i: i >= len(t) or not (b <= ord(t[i]) < b + 0x80)
    nukta = {0x15:'k',0x16:'kh',0x17:'g',0x1C:'z',0x21:'r',0x22:'rh',0x2B:'f',0x2F:'y'}
    i = 0
    while i < len(t):
        c = ord(t[i]) - b
        if l == 'bn' and t[i] == 'ৎ': out.append('t'); i += 1; continue
        if not 0 <= c < 0x80: out.append(t[i]); i += 1; continue
        if c in CONS:
            s = CONS[c]
            if i + 1 < len(t) and ord(t[i+1]) - b == 0x3C: s = nukta.get(c, s); i += 1
            if l == 'bn' and s == 'v': s = 'b'
            if l == 'bn' and c == 0x2F: s = 'j'
            out.append(s); i += 1; n = ord(t[i]) - b if i < len(t) else -1
            if n == 0x4D: i += 1
            elif n in SIGN: out.append(SIGN[n]); i += 1
            elif word_end(i) and l in ('hi', 'mr', 'gu', 'bn'): 
                if len(out) == 1 or out[-2] == ' ': out.append('a')      # a word of one letter keeps its vowel
            else: out.append('o' if l == 'bn' else 'a')
        elif c in VOW: out.append('o' if l == 'bn' and c == 5 else VOW[c]); i += 1
        elif c in (1, 2): out.append('n' if not (c == 2 and l == 'te' and word_end(i + 1)) else 'm'); i += 1
        elif c == 3: out.append('h'); i += 1
        else: i += 1
    return ''.join(out)
def tidy(s):
    s = re.sub(r'[^a-z ]+', '', s); s = re.sub(r'([a-z])\1+', r'\1', s); return re.sub(r' +', ' ', s).strip()
_G = None
SAY = {'maia': 'maya', 'leo': 'leo', 'theo': 'teo', 'lina': 'lina', 'jonas': 'jonas', 'adam': 'adam'}     # the people of the game, as most will say them
def words(t, l):
    """the words of a line of English, French or Portuguese, as g2p.py wants them"""
    t = t.lower().replace('’', "'").replace('-', ' ').replace("'", ' ' if l == 'fr' else "'"); return [w for w in re.sub(r"[^\w' ]|_", ' ', t).split() if not re.search(r'\d', w) and re.search(r'\w', w)]
def spoken(t, l):
    global _G
    if _G is None: import json, os; _G = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'g2p.json'), encoding='utf8'))
    return tidy(' '.join(SAY.get(w) or _G[f'{l} {w}'] for w in words(t, l)))
def sound(t, l):
    """text in the writing of language l -> letters by sound; words in Latin writing inside it stay as they are; English, French and Portuguese are not written as they sound, so they go by g2p.json"""
    if l in ('en', 'fr', 'pt'): return spoken(t, l)
    t = t.lower().replace('’', "'").replace('-', ' ').replace("'", ' ' if l == 'fr' else '')
    t = re.sub(r'[\u200b-\u200f]', '', t)
    if l in BASE: t = indic(t, l)
    elif l == 'ar': t = ''.join(AR.get(c, '' if '\u064b' <= c <= '\u0652' else c) for c in t.replace('ـ', ''))
    elif l == 'zh':
        from pypinyin import lazy_pinyin
        t = ' '.join(lazy_pinyin(t))
        t = t.replace('ü', 'v')
    if l == 'es': t = t.replace('ñ', 'ny')
    t = t.replace('œ', 'oe').replace('æ', 'ae').replace('ß', 'ss').replace('ç', 's')
    t = ''.join(c for c in unicodedata.normalize('NFD', t) if not unicodedata.combining(c))
    return tidy(re.sub(r'[^\w ]|_', ' ', t))
if __name__ == '__main__':
    for l, s in [('te','తలుపు తెరువు రా బాబాయ్ మంచం'),('hi','दरवाज़ा खोल यार, जल्दी कर'),('mr','दार उघड ना रे'),('bn','দরজাটা খোলো তো'),('gu','બારણું ખોલ ને'),('ta','கதவைத் திற டா'),('ar','افتح الباب يلا'),('zh','快把门打开吧'),('fr',"ouvre-moi la porte, t'inquiète"),('es','ábreme la puerta, niño'),('pt','abre aí a porta, não'),('en',"gimme the door, open 'er up")]: print(l, s, '->', sound(s, l))
