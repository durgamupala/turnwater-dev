#!/usr/bin/env python3
"""Theory page for an invention (owner 11 Dec 12:55: each invention gets a detailed theory page next to its physical
design). Plain python: reads the item spec, the craft assembly record and the fit report, writes Markdown.
   python3 theory.py SPEC.json ASSEMBLY.json FIT.json OUT.md
Everything comes from the engine's own spec and what the build measured; nothing is compared with known objects."""
import json, sys, math
spec, asm, fit, out = sys.argv[1:5]
S = json.load(open(spec)); A = json.load(open(asm)); Fj = json.load(open(fit)); Fj = Fj.get('fit', Fj)
AS = S['fit']['assembly']; T = dict(AS.get('theory') or {}, **S.get('theory', {})); E = S.get('engine', {}); g = 9.81   # designers (space/*.py) keep it in fit.assembly.theory
L = ['# %s' % S.get('name', S['id']), '']
L += ['*Need it answers:* %s.  *Made by:* %s.' % (E.get('need', 'not given'), E.get('people', 'the people of Veyra')), '']
L += ['## What it does', T.get('does') or (AS.get('features') or [{}])[0].get('does', 'see how it works below'), '']
L += ['## The principle', T.get('principle', '(the engine gives no principle for this invention)'), '']
how = T.get('how')
if not how:
  mv, seen_ = [], set()
  for m in A.get('motion', []):
    k_ = tuple(m['moving_parts'])
    if k_ not in seen_: seen_.add(k_); mv.append(m)
  how = ' '.join('Part%s %s turn%s about joint %s through %s to %s degrees.' % ('s' if len(m['moving_parts']) > 1 else '', ', '.join(m['moving_parts']), '' if len(m['moving_parts']) > 1 else 's', m['joint'], *m['range_deg']) for m in mv) or 'It has no moving joints: it works by its shape and materials.'
L += ['## How it works', how, '']
# numbers: measured by the build and the fit, plus the engine's own figures
nums = [('Size (m)', ' x '.join('%.2f' % x for x in Fj.get('size_m', []))), ('Mass as built', '%.1f kg (parts %.1f kg + fasteners %.2f kg)' % (A['mass_kg'], sum(p['mass_kg'] for p in A['parts']), sum(f['mass_kg'] for f in A['fasteners']))),
        ('Parts', '%d parts held by %d fasteners and joints' % (A['n_parts'], len(A['fasteners'])))]
if T.get('arm_m') and T.get('drum_r_m'):
  ma = T['arm_m'] / T['drum_r_m']; ld = T.get('load_kg', S['fit'].get('payload_kg', 0))
  nums += [('Mechanical advantage', '%.1f (arm %.2f m over drum radius %.2f m)' % (ma, T['arm_m'], T['drum_r_m'])),
           ('Force at the handle for %g kg' % ld, '%.0f N (%.0f kg-force), friction not counted' % (ld * g / ma, ld / ma)),
           ('Rope per turn', '%.2f m' % (2 * math.pi * T['drum_r_m']))]
for k, v in list(T.items()) + list((T.get('numbers') or {}).items()):
  if isinstance(v, (int, float)) and k not in ('arm_m', 'drum_r_m'): nums.append((k.replace('_', ' '), v))
L += ['## The numbers', '| | |', '|---|---|'] + ['| %s | %s |' % (a, b) for a, b in nums] + ['']
L += ['## Parts', '| Part | Shape | Material | Volume (l) | Mass (kg) |', '|---|---|---|---|---|'] + ['| %s | %s | %s | %.2f | %.2f |' % (p['name'], p['shape'], p['material'], p['volume_l'], p['mass_kg']) for p in A['parts']] + ['']
L += ['## Joints and fasteners', '| Joint | Kind | Joins | Through (mm) | Size (mm) | Material |', '|---|---|---|---|---|---|'] + \
     ['| %s | %s | %s + %s | %.0f | %.0f | %s |' % (f['joint'], f['kind'], f['a'], f['b'], f['grip_m'] * 1000, f['d_m'] * 1000, f['material']) for f in A['fasteners']] + ['']
# assembly order: start from the heaviest part, add parts as joints reach them
pm = {p['id']: p for p in A['parts']}
def _z(q): return (q['c'][2] if 'c' in q else (q['p0'][2] + q.get('p1', q['p0'])[2]) / 2 if 'p0' in q else min(x[2] for x in q['pts']) if 'pts' in q else 9)
start = min(AS['parts'], key=lambda q: (round(_z(q), 2), -pm[q['id']]['mass_kg']))['id']   # build up from the ground
done = {start}; steps = ['Lay out the %s.' % pm[start]['name']]
left = list(A['fasteners'])
while left:
  reach_ = [f for f in left if (f['a'] in done) != (f['b'] in done)]; reach_.sort(key=lambda f: (f['kind'] in ('bearing', 'lashing', 'glue'), -max(pm.get(f['a'], {'mass_kg': 0})['mass_kg'], pm.get(f['b'], {'mass_kg': 0})['mass_kg'])))   # structure first, heavy members first, turning parts last
  nxt = reach_[0] if reach_ else left[0]
  left.remove(nxt); new_ = nxt['b'] if nxt['a'] in done else nxt['a']
  how_ = {'bolt': 'bolt it with a %d mm %s bolt, washer and nut', 'pin': 'pin it with a %d mm %s pin and cotter', 'axle': 'run a %d mm %s axle through', 'peg': 'drive a %d mm %s peg through',
          'rivet': 'rivet it with a %d mm %s rivet', 'lashing': 'lash it with %s cord%s', 'hinge': 'hang it on a %d mm %s hinge', 'bearing': 'set a %d mm %s bush in it for the shaft', 'weld': 'weld it (%d mm %s bead)', 'glue': 'glue it%s%s'}[nxt['kind']]
  args = ('', '') if nxt['kind'] == 'glue' else (nxt['material'], '') if nxt['kind'] == 'lashing' else (round(nxt['d_m'] * 1000), nxt['material'])
  steps.append('%s %s to the %s: %s.' % ('Add the' if new_ not in done else 'Join the', pm.get(new_, {'name': new_})['name'], pm.get(nxt['a'] if new_ == nxt['b'] else nxt['b'], {'name': '?'})['name'], how_ % args))
  done.add(new_)
L += ['## How it is put together'] + ['%d. %s' % (i + 1, s) for i, s in enumerate(steps)] + ['']
mats = sorted({p['material'] for p in A['parts']} | {f['material'] for f in A['fasteners']})
L += ['## Materials', ', '.join(mats) + '.', '']
L += ['## Build checks', 'Build: **%s**%s' % (A['verdict'], ('. ' + '; '.join(A['issues'])) if A['issues'] else ': every part is joined, every fastener passes through the parts it holds, and the moving parts turn freely through their range.'),
      'Fit: **%s**%s' % (Fj.get('verdict'), ('. ' + '; '.join(Fj.get('issues', []))) if Fj.get('issues') else '.'), '']
if T.get('notes'): L += ['*Notes:* ' + T['notes'], '']
open(out, 'w').write('\n'.join(L)); print('THEORY', out, len(L), 'lines')
