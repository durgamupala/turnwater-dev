"""The lettering of the shop boards: python3 letters.py <folder with the @fontsource packages> <game/public/street_deep>
Ten free faces (SIL Open Font License, from npm @fontsource/<name>), cut down to the letters a board needs. The licence lets a cut-down face go out only under another name, so each is called after its shop; the makers and the licence stand in letters_OFL.txt. Needs fonttools and brotli."""
import sys, glob, os
from fontTools import subset
from fontTools.ttLib import TTFont
SRC, OUT = sys.argv[1:3]; KEEP = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 &.,'\u2019-"
FACES = dict(marlowe='abril-fatface', fenwick='bevan', hollis='chonburi', dunne='federo', pellow='goudy-bookletter-1911', ferryman='im-fell-double-pica-sc', ashdown='league-gothic', orrin='old-standard-tt', arkwell='arbutus-slab', bram='yeseva-one')
notes, lic = [], ''
for shop, face in FACES.items():
    f = [x for x in sorted(glob.glob(f'{SRC}/{face}/package/files/{face}-latin-*-normal.woff2')) if '-ext-' not in x][-1]; t = TTFont(f); o = subset.Options(); o.layout_features = ['kern']; o.hinting = False; o.name_IDs = [0, 1, 2, 4, 6, 13, 14]; o.notdef_outline = True
    s = subset.Subsetter(o); s.populate(text=KEEP); s.subset(t); name = f'Turnwater {shop}'
    for r in list(t['name'].names):
        if r.nameID in (1, 4, 16): r.string = name
        elif r.nameID == 6: r.string = name.replace(' ', '')
    if 'CFF ' in t: t['CFF '].cff.fontNames = [name.replace(' ', '')]
    t.flavor = 'woff2'; p = f'{OUT}/letters_{shop}.woff2'; t.save(p); txt = open(f'{SRC}/{face}/package/LICENSE').read(); cut = txt.find('This Font Software is licensed'); notes.append(f'letters_{shop}.woff2: cut down from {face}\n{txt[:cut].strip()}'); lic = txt[cut:]; print(shop, face, os.path.getsize(p))
open(f'{OUT}/letters_OFL.txt', 'w').write('\n\n'.join(notes) + '\n\n' + lic)
