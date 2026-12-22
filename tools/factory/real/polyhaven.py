"""Poly Haven CC0 downloads, cached under $PH_CACHE (default /tmp/ph). Model -> .gltf path; texture -> {map: path}; hdri -> path."""
import json, os, urllib.request

CACHE = os.environ.get('PH_CACHE', '/tmp/ph')
UA = {'User-Agent': 'asset-tools/1.0'}


def _get(url, path):
    if os.path.exists(path):
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f'{path}.part{os.getpid()}'
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(tmp, 'wb') as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    os.replace(tmp, path)
    return path


def files(asset):
    return json.load(open(_get(f'https://api.polyhaven.com/files/{asset}', f'{CACHE}/{asset}/files.json')))


def model(asset, res='1k'):
    g = files(asset)['gltf']
    g = g.get(res, g[min(g)])['gltf']
    root = f'{CACHE}/{asset}/{res}'
    for rel, f in g['include'].items():
        _get(f['url'], f'{root}/{rel}')
    return _get(g['url'], f'{root}/{asset}.gltf')


def texture(asset, res='2k'):
    """Keys: diff, nor (OpenGL), rough, disp, ao (those the asset has)."""
    want = {'Diffuse': 'diff', 'nor_gl': 'nor', 'Rough': 'rough', 'Displacement': 'disp', 'AO': 'ao'}
    out = {}
    d = files(asset)
    for k, v in d.items():
        if k in want:
            r = v.get(res) or v[sorted(v)[0]]
            f = r.get('jpg') or r.get('png')
            out[want[k]] = _get(f['url'], f'{CACHE}/{asset}/{res}_{want[k]}{os.path.splitext(f["url"])[1]}')
    return out


def single(asset, key, res='1k'):
    """One named map of a model or texture ('Alpha', 'dry_diff'...), or None when the asset has no such map."""
    v = files(asset).get(key)
    if not v:
        return None
    f = v[res].get('png') or v[res]['jpg']
    return _get(f['url'], f'{CACHE}/{asset}/{res}_{key}{os.path.splitext(f["url"])[1]}')


def hdri(asset, res='4k'):
    return _get(files(asset)['hdri'][res]['hdr']['url'], f'{CACHE}/{asset}/{res}.hdr')
