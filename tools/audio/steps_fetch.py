"""Fetch CC0 footstep/hoof/gear sources from opengameart.org into /tmp/stp/raw/<slug>/ and record licence + author.
Usage: python3 steps_fetch.py slug [slug...]   (writes /tmp/stp/raw/meta.json). Only pages whose licence list is exactly CC0 are kept."""
import sys, re, json, subprocess, os, time, html
UA = "Mozilla/5.0 (audio-asset-fetch)"
ROOT = '/tmp/stp/raw'
def get(u, out=None):
    a = ['curl', '-s', '-L', '--max-time', '300', '-A', UA, u] + (['-o', out] if out else [])
    return subprocess.run(a, capture_output=True).stdout
mp = f'{ROOT}/meta.json'; meta = json.load(open(mp)) if os.path.exists(mp) else {}
for slug in sys.argv[1:]:
    h = get('https://opengameart.org/content/' + slug).decode('utf8', 'ignore')
    title = html.unescape(re.search(r'<title>(.*?)\|', h).group(1).strip()) if '<title>' in h else slug
    au = re.search(r'Author:.*?<a href="/users/[^"]+">([^<]+)', h, re.S)
    lics = sorted(set(re.findall(r'class=[\'"]license-name[\'"]>([^<]+)', h)))
    files = sorted(set(re.findall(r'https://opengameart.org/sites/default/files/[^"\']+', h)))
    files = [f for f in files if re.search(r'\.(ogg|wav|mp3|flac|zip|rar|7z)$', f, re.I)]
    ok = lics == ['CC0']
    print(slug, '|', title, '|', au.group(1) if au else '', '|', lics, '|', [os.path.basename(f) for f in files], '' if ok else 'SKIP (not CC0-only)')
    if not ok: continue
    d = f'{ROOT}/{slug}'; os.makedirs(d, exist_ok=True)
    for f in files:
        fn = os.path.join(d, os.path.basename(f))
        if not os.path.exists(fn): get(f, fn)
    meta[slug] = dict(title=title, author=au.group(1) if au else '', licence='CC0 1.0', files=files, url='https://opengameart.org/content/' + slug)
    time.sleep(0.5)
json.dump(meta, open(mp, 'w'), indent=1)
