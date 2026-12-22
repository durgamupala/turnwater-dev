"""Blind photo test pack: our pictures shuffled among real photographs, same size, same JPEG path, neutral names, no metadata.

  python blind_pack.py OUT_DIR SEED --ours a.jpg b.jpg --real x.jpg y.jpg ...

Writes OUT_DIR/pic_01.jpg ... and the answer key to OUT_DIR.key.json (outside the folder the reviewer opens).
Pass rule (score.py): a reviewer who never saw the item calls ours a photo as often as the real ones."""
import argparse, json, random, os
from PIL import Image

LONG = 1000


def main():
    a = argparse.ArgumentParser()
    a.add_argument('out'), a.add_argument('seed', type=int)
    a.add_argument('--ours', nargs='+', required=True), a.add_argument('--real', nargs='+', required=True)
    a = a.parse_args()
    items = [(p, 'ours') for p in a.ours] + [(p, 'real') for p in a.real]
    random.Random(a.seed).shuffle(items)
    os.makedirs(a.out)
    key = {}
    for i, (p, kind) in enumerate(items, 1):
        m = Image.open(p).convert('RGB')
        k = LONG / max(m.size)
        m = m.resize((round(m.width * k), round(m.height * k)), Image.LANCZOS)
        clean = Image.new('RGB', m.size)
        clean.paste(m)
        clean.save(f'{a.out}/pic_{i:02d}.jpg', quality=88)
        key[f'pic_{i:02d}'] = {'kind': kind, 'src': p}
    json.dump(key, open(a.out.rstrip('/') + '.key.json', 'w'), indent=1)


main()
