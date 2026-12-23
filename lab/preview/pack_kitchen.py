#!/usr/bin/env python3
"""Puts the kitchen's pictures beside an already built kitchen.html: python3 lab/preview/pack_kitchen.py <built folder>
The two films travel as text, because an artifact serves no .bin; a small fetch in the page turns them back."""
import base64, json, os, shutil, sys
o = sys.argv[1]; pub = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../game/public'); os.makedirs(o + '/kitchen', exist_ok=True); os.makedirs(o + '/next/font', exist_ok=True)
for f in os.listdir(pub + '/kitchen'):
    if f.endswith('.bin'): json.dump([{'b64': base64.b64encode(open(f'{pub}/kitchen/{f}', 'rb').read()).decode()}], open(f'{o}/kitchen/{f}.json', 'w'))
    else: shutil.copy(f'{pub}/kitchen/{f}', f'{o}/kitchen/{f}')
for w in ('bc600', 'bc800'): shutil.copy(f'{pub}/next/font/{w}.woff2', f'{o}/next/font/{w}.woff2')
SHIM = '<script>(()=>{const real=window.fetch.bind(window);window.fetch=async(u,q)=>{const url=String(u?.url??u);if(!url.endsWith(".bin"))return real(u,q);const r=await real(url+".json");if(!r.ok)return r;const s=atob((await r.json())[0].b64),b=new Uint8Array(s.length);for(let i=0;i<s.length;i++)b[i]=s.charCodeAt(i);return new Response(b)}})()</script>'
h = open(o + '/kitchen.html').read(); assert '<title>' in h and SHIM not in h; i = h.index('<title>'); open(o + '/kitchen.html', 'w').write(h[:i] + SHIM + h[i:])
