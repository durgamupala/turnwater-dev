#!/usr/bin/env python3
"""Freeze the game's asset set from the pipelines' owner decisions.

Reads tools/pipes/GAME_FREEZE.json on the shared pipes branch (claude/project-thread-hukg42; the asset thread's list of
the game-ready glb for every OWNER_APPROVED final / prelaunch / postlaunch item: the judged job's glb for finals, the
newest pod final otherwise; "needs" = not exact yet), falls back to OWNER_APPROVED.json + the review sheet's job folder,
and writes game/public/freeze/manifest.json. With --fetch it downloads those glbs from the private agole repo, pinned
to one commit, into game/public/freeze/ (git-ignored: the build copies them into the deployed site).

  python3 tools/game/freeze.py [--fetch]
Rule (owner 10 Dec): game scenes use ONLY pipeline output. A model that is not in this manifest cannot be loaded by the
game (src/assets.ts refuses it).
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'game', 'public', 'freeze')
PIPES = 'claude/project-thread-hukg42'
KEEP = ('final', 'prelaunch', 'postlaunch')

def gh(path, raw=False):
    h = ['-H', 'Accept: application/vnd.github.raw'] if raw else []
    r = subprocess.run(['gh', 'api', *h, path], capture_output=True)
    return r.stdout

def ls(sha, p):
    try: return json.loads(gh(f'repos/durgamupala/agole/contents/{p}?ref={sha}'))
    except Exception: return []

def main():
    fetch = '--fetch' in sys.argv
    show = lambda f: json.loads(subprocess.run(['git', '-C', ROOT, 'show', f'origin/{PIPES}:tools/pipes/{f}'], capture_output=True, text=True, check=True).stdout)
    approved = show('OWNER_APPROVED.json')['items']
    try: gf = show('GAME_FREEZE.json'); gfi = gf['items']
    except Exception: gf, gfi = {}, {}
    sha = json.loads(gh(f'repos/durgamupala/agole/branches/{PIPES}'))['commit']['sha']
    items, missing = {}, {}
    # GAME_FREEZE entries the approval list doesn't carry (yet) count with their own status (the asset thread owns both)
    for k, g in gfi.items():
        if k not in approved and g.get('status') in KEEP: approved[k] = {'status': g['status'], 'pipeline': g.get('pipeline'), 'note': g.get('source', '')}
    for k, v in approved.items():
        if v['status'] not in KEEP: continue
        g = gfi.get(k, {}); glb = g.get('glb') or v.get('glb')
        if g.get('maps_dir'):
            missing[k] = {'status': v['status'], 'pipeline': v.get('pipeline'), 'why': 'sphere maps', 'maps_dir': g['maps_dir'], 'maps': g.get('maps')}
            continue
        if not glb:
            m = re.match(r'(p\d+\w*/results/[^/]+)', v.get('sheet', ''))
            if m:
                for d in (m.group(1) + '/final', m.group(1)):
                    hits = [x for x in ls(sha, 'pipes/' + d) if isinstance(x, dict) and x['name'] == k + '.glb']
                    if hits: glb = hits[0]['path']; size = hits[0]['size']; break
        if not glb:
            missing[k] = {'status': v['status'], 'pipeline': v.get('pipeline'), 'why': 'no glb path (render-only item, or sheet without a pod job)'}
            continue
        items[k] = {'status': v['status'], 'pipeline': v.get('pipeline'), 'src': glb, 'file': k + '.glb', 'note': v.get('note', '')[:200]}
        if g.get('needs'): items[k]['needs'] = g['needs']
        if g.get('source'): items[k]['source'] = g['source']
    man = {'_doc': __doc__.strip().splitlines()[0], 'agole_commit': sha, 'pipes_branch': PIPES, 'items': items, 'not_loadable': missing,
           'world': gf.get('world', {}), 'render': gf.get('render', {})}
    os.makedirs(OUT, exist_ok=True)
    json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)
    print('frozen', len(items), 'loadable;', len(missing), 'without a glb')
    if fetch:
        def get(kv):
            k, v = kv; dst = os.path.join(OUT, v['file'])
            if os.path.exists(dst) and os.path.getsize(dst) > 0 and not os.environ.get('REFETCH') and open(dst, 'rb').read(4) == b'glTF': return k, 'cached'   # a cached 404 body is refetched
            m = re.match(r'turnwater-dev branch (\S+) \((\w+)\): (\S+)', v['src'])
            if m:   # a pipeline thread's own game build on its turnwater-dev branch, pinned to a commit
                subprocess.run(['git', '-C', ROOT, 'fetch', '-q', 'origin', m.group(1)], check=False)
                b = subprocess.run(['git', '-C', ROOT, 'show', f'{m.group(2)}:{m.group(3)}'], capture_output=True).stdout
            else:
                b = gh(f'repos/durgamupala/agole/contents/{v["src"]}?ref={sha}', raw=True)
            if b[:4] != b'glTF':   # a 404 body or an LFS pointer is not a model: never ship it as one
                if os.path.exists(dst): os.remove(dst)
                return k, 'NOT A GLB (' + b[:60].decode('utf-8', 'replace').replace(chr(10), ' ') + ')'
            open(dst, 'wb').write(b); return k, len(b)
        bad = []
        with ThreadPoolExecutor(6) as ex:
            for r in ex.map(get, items.items()):
                print(*r)
                if str(r[1]).startswith('NOT A GLB'): bad.append(r[0])
        if bad:   # drop them from the manifest, so the game skips them instead of requesting a missing file
            for k in bad: man['not_loadable'][k] = 'glb path not found at the pinned commit'; items.pop(k, None)
            json.dump(man, open(os.path.join(OUT, 'manifest.json'), 'w'), indent=1)

if __name__ == '__main__': main()
