#!/usr/bin/env python3
"""The public copy of An Inch: python3 lab/launch/build.py OUT PER_SCENE.json [--feedback URL]
Which scenes are in it: those of PER_SCENE.json. More than seven = the whole game is switched on (INCH_MORE).
Takes the game as it is (nothing in game/ is changed), puts the network loading, the credits, the "early version" line and the feedback button into a copy of the source, and writes a folder that can lie at any address.
PER_SCENE.json comes from lab/launch/perscene.cjs. Every replacement must fit exactly, else it stops."""
import sys, os, re, json, hashlib, shutil, subprocess, tempfile, glob
args = [a for a in sys.argv[1:]]; fb = ''
if '--feedback' in args: i = args.index('--feedback'); fb = args[i + 1]; del args[i:i + 2]
out, per = os.path.abspath(args[0]), json.load(open(args[1])); order, after = per['_order'], per['_next']; whole = len(order) > 7; here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(os.path.dirname(here)); game = root + '/game'
assert not os.path.exists(out) or not os.listdir(out), out + ' is not empty'; os.makedirs(out + '/f', exist_ok=True)
sha = subprocess.check_output(['git', '-C', root, 'log', '-1', '--format=%h', '--', 'game'], text=True).strip(); ver = sha + '-' + subprocess.check_output(['date', '-u', '+%d%b%H%M'], text=True).strip()
src = game + '/launch_src'; shutil.rmtree(src, ignore_errors=True); shutil.copytree(game + '/src', src)
def put(f, *pairs):
    p = src + '/inch/' + f; t = open(p).read()
    for a, b, n in pairs:
        assert t.count(a) == n, f'{f}: {t.count(a)} times instead of {n}: {a[:80]}'; t = t.replace(a, b)
    open(p, 'w').write(t)
W = [l.rstrip('\n') for l in open(here + '/words.txt') if l.strip()]; assert all(l.count('|') == 11 for l in W)
CR = [l.strip() for l in open(here + '/credits.txt') if l.strip()]
shutil.copy(here + '/feedback.ts', src + '/inch/ui/feedback.ts')
put('ui/words.ts', ('Something went wrong. Your place in the story is saved.|', '\n'.join(W) + '\nSomething went wrong. Your place in the story is saved.|', 1))
put('ui/front.ts',
    ('export const front = new Front();', 'export const front = new Front(); (globalThis as { INCH_FRONT?: Front }).INCH_FRONT = front;', 1),
    ("import { INK, layer } from './look';", "import { INK, layer } from './look';\nimport { canTell, tell } from './feedback';", 1),
    # the first line of the page: what this is
    ('<div class="mid"></div><div class="dots">', "${w('Early version', 'span', 'ev')}<div class=\"mid\"></div><div class=\"dots\">", 1),
    ('.fr0 .card{width', '.fr0 .ev{position:absolute;left:calc(env(safe-area-inset-left) + 24px);top:calc(env(safe-area-inset-top) + 12px);height:44px;display:flex;align-items:center;font-size:calc(17px*var(--s));color:#a9b4bc}.fr0 .pc{display:block;font-weight:600;font-size:calc(17px*var(--s));color:#c6cfd6;margin-bottom:2px;font-variant-numeric:tabular-nums}.fr0.may .pc{display:none}.fr0 .home{max-height:100%}.fr0 .home:has(#radio) h1{margin-bottom:18px;font-size:calc(42px*var(--s))}.fr0 .mid:has(#radio){top:calc(env(safe-area-inset-top) + 58px);bottom:calc(env(safe-area-inset-bottom) + 12px)}.fr0 .home:has(#radio) .t{min-height:50px;padding:6px 0}.fr0 .card{width', 1),
    ("<h1>${v.whole ? NAME : ''}</h1>", "<h1>${v.whole ? NAME : ''}</h1>" + ('' if whole else "${v.whole ? '' : w('Early version: the first ten minutes of the story.', 'p', 'bad')}"), 1),
    ("<button class=\"t\" id=\"set\">${w('Settings')}</button>", "<button class=\"t\" id=\"set\">${w('Settings')}</button>${canTell() ? `<button class=\"t\" id=\"fb\">${w('Tell us what you think')}</button>` : ''}", 1),
    ('</div>`; this.fell = false;', "</div>`; if (this.fell) try { localStorage.setItem('inch.light', '1'); } catch { /* private window */ } this.fell = false;", 1),
    # room for the number
    ('bottom:calc(env(safe-area-inset-bottom) + 104px)', 'bottom:calc(env(safe-area-inset-bottom) + 132px)', 1), ('bottom:calc(env(safe-area-inset-bottom) + 128px)', 'bottom:calc(env(safe-area-inset-bottom) + 156px)', 1), ('bottom:calc(env(safe-area-inset-bottom) + 84px)', 'bottom:calc(env(safe-area-inset-bottom) + 108px)', 1), ('bottom:calc(env(safe-area-inset-bottom) + 100px)', 'bottom:calc(env(safe-area-inset-bottom) + 122px)', 1),
    ("tap('set', () => this.menu.open('set'));", "tap('set', () => this.menu.open('set')); tap('fb', tell);", 1),
    # how far the loading is, in a number too
    ('<div class="bar"><i></i></div><small>', '<div class="bar"><i></i></div><b class="pc"></b><small>', 1),
    ("style.transform = `scaleX(${k})`; }", "style.transform = `scaleX(${k})`; this.low.querySelector<HTMLElement>('.pc')!.textContent = k > 0 ? Math.round(k * 100) + '%' : ''; }", 1))
put('ui/menu.ts',
    ("import { layer } from './look';", "import { layer } from './look';\nimport { canTell, tell } from './feedback';\nconst CREDITS: string[] = " + json.dumps(CR, ensure_ascii=False) + ', given = new Set<string[]>();', 1),
    ("constructor(private host: MenuHost) { this.el.setAttribute('role', 'dialog');", "constructor(private host: MenuHost) { given.add(this.credits); this.el.setAttribute('role', 'dialog');", 1),
    ('${this.credits.map((c) => `<p>${c}</p>`)', "${w('All voices are made by a computer. The people are invented.', 'p', 'said')}${[...new Set([...[...given].flat(), ...CREDITS])].map((c) => `<p dir=\"ltr\" style=\"margin-top:12px;font-size:calc(15px*var(--s));user-select:text\">${c}</p>`)", 1),
    ("<button class=\"t\" id=\"set\">${w('Settings')}</button>${s ?", "<button class=\"t\" id=\"set\">${w('Settings')}</button>${canTell() ? `<button class=\"t\" id=\"fb\">${w('Tell us what you think')}</button>` : ''}${s ?", 1),
    # opened from the front page nothing may shine through
    ("this.alone = !!only;", "this.alone = !!only; this.el.style.background = only ? '#070a0e' : '';", 1),
    ("this.tap('#set', () => this.go('set'));", "this.tap('#set', () => this.go('set')); this.tap('#fb', tell);", 1))
put('page.ts',
    ('await start(at);', 'await safe(at);', 2),
    ('let last = 0, begun = false;', """const NET = (globalThis as unknown as { INCH_NET: { scene(s: string): void; there(s: string): void } }).INCH_NET;
/** a part comes in: the line shows how far; if it cannot be, the page says so instead of staying black */ async function safe(at: SceneId) { NET.scene(at); try { await start(at); } catch (e) { console.error(e); ready = false; front.fail(/memory|alloc/i.test(String(e)) ? 'memory' : 'other'); await new Promise(() => undefined); } NET.there(at); }
let last = 0, begun = false;""", 1))
# a phone that ran out of memory once draws fewer dots from then on
put('film.ts', ('constructor(private scene: THREE.Scene, dpr?: number) {', "constructor(private scene: THREE.Scene, dpr?: number) { let light = false; try { light = localStorage.getItem('inch.light') === '1'; } catch { /* private window */ } if (light && dpr === undefined) dpr = 1.15;", 1))
tmp = tempfile.mkdtemp()
r = subprocess.run(['npx', 'rolldown', './launch_src/inch/page.ts', '--format', 'iife', '--platform', 'browser', '--minify', '--no-codeSplitting', '-o', tmp + '/p.js'], cwd=game, capture_output=True, text=True)
shutil.rmtree(src); assert r.returncode == 0 and os.path.exists(tmp + '/p.js'), r.stdout[-3000:] + r.stderr[-3000:]
js = open(tmp + '/p.js').read().replace('{}.url', 'document.baseURI').replace('{}.env.DEV', 'false').replace('{}.env.BASE_URL', '"./"'); assert '{}.env' not in js
h = lambda b: hashlib.sha256(b).hexdigest()[:12]
def lay(b, ext): n = 'f/' + h(b) + '.' + ext; open(out + '/' + n, 'wb').write(b); return n
for w in re.findall(r'next/font/(bc\d+)\.woff2', js): js = js.replace(f'next/font/{w}.woff2', lay(open(f'{game}/public/next/font/{w}.woff2', 'rb').read(), 'woff2'))
P = game + '/public/'; names = [l.strip() for l in open(root + '/lab/inch_lead/files.txt') if l.strip()]; names += [f for s in order for f in per[s]]; names += [os.path.relpath(f, P) for f in sorted(glob.glob(P + 'inch/talk/*')) if os.path.isfile(f)]
where, miss = {}, []
for f in dict.fromkeys(names):
    if f.endswith('.woff2'): continue
    if not os.path.isfile(P + f): miss.append(f); continue
    b = open(P + f, 'rb').read(); where[f] = [lay(b, f.rsplit('.', 1)[1]), len(b)]
scenes = {s: [f for f in per[s] if f in where] for s in order}
net = open(here + '/net.js').read()
for a, b in (('@@W@@', json.dumps(where)), ('@@S@@', json.dumps(scenes)), ('@@N@@', json.dumps({s: n for s, n in after.items() if n in order})), ('@@V@@', ver)): assert net.count(a) == 1; net = net.replace(a, b)
flags = 'globalThis.INCH_TRY=true;' + ('globalThis.INCH_MORE=true;' if whole else '') + 'globalThis.INCH_FEEDBACK=' + json.dumps(fb) + ';'; main = lay((flags + net + '\n' + js).encode(), 'js')
page = open(here + '/index.html').read(); assert page.count('@@MAIN@@') == 1; open(out + '/index.html', 'w').write(page.replace('@@MAIN@@', main).replace('@@V@@', ver))
for f in glob.glob(here + '/still/*'): shutil.copy(f, out)
shutil.copy(P + 'next/font/OFL.txt', out + '/font_licence.txt')
esc = lambda t: t.replace('&', '&amp;').replace('<', '&lt;')
open(out + '/credits.html', 'w').write(open(here + '/credits_page.html').read().replace('@@LINES@@', '\n'.join(f'<p>{esc(c)}</p>' for c in ['Fiddle: "Klunkelåtten", trad., HF2 Hardanger Fiddle Dataset, University of Oslo. CC BY 4.0 (creativecommons.org/licenses/by/4.0/), cut and made quieter.'] + CR)))
size = sum(os.path.getsize(f) for f in glob.glob(out + '/**/*', recursive=True) if os.path.isfile(f)); assert max(os.path.getsize(f) for f in glob.glob(out + '/f/*')) < 95e6
json.dump(dict(version=ver, commit=sha, files=len(where), bytes=size, scenes={s: sum(where[f][1] for f in scenes[s]) for s in order}, main=main, feedback=bool(fb)), open(out + '/version.json', 'w'), indent=1)
print(ver, len(where), 'files', round(size / 1e6), 'MB; page', len(js) // 1000, 'kB;', {s: round(sum(where[f][1] for f in scenes[s]) / 1e6, 1) for s in order}); print('missing:', miss) if miss else None
