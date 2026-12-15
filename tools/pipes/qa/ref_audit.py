"""Eye-check the real photos that judge an item (15 Dec, owner: 'real photo taken itself is bad ... that bad photo might
have made pipeline build bad'). Bad refs do not only spoil a score: threads TUNE toward them (pump drill refs were power
drills, water pumps and a patent page; a poor hatchback photo set the car bar).

1) Sheet:  CLIP_ENV python ref_audit.py SUBJECTS.json OUT_DIR [ID ...]
   Same reference set photo_ref.py uses (qa/photo_ref.gather: cached search, title filters, earlier eye drops, dedupe,
   relevance gate). Writes OUT_DIR/<id>_refs.jpg (numbered tiles, title, size, auto flags) + <id>_refs.json.
   Auto flags are hints for the eye, never a verdict: small (< REF_MIN_PX short side), grey, render/drawing/toy/text/
   person-heavy captions winning, far from the set (outlier).
2) Look at every tile against the REF STANDARD (LESSONS.md 'Reference photo standard'), then record:
   python3 ref_audit.py --record OUT_DIR ID --drop 3,7,12 [--note 'why'] [--by thread]
   -> qa/ref_checks.json[ID] = {seen: every title on the sheet, drop: titles dropped, keep_n, note, by, date}.
   photo_ref then never uses dropped titles and reports refs_checked (all used titles seen by an eye) per item.
   precheck.sh does not count a PASS whose refs are unchecked, and an item with fewer than REF_MIN_KEPT (8) eye-kept refs
   needs a better query, not tuning.
"""
import os, sys, json, time, re
HERE = os.path.dirname(os.path.abspath(__file__))
CHECKS = os.environ.get('REF_CHECKS', os.path.join(HERE, 'ref_checks.json'))

def record(out, sid, drop, note, by):
  a = json.load(open(os.path.join(out, '%s_refs.json' % sid)))
  titles = [r['title'] for r in a['refs']]
  dd = [titles[int(k) - 1] for k in drop if k]
  try: C = json.load(open(CHECKS))
  except Exception: C = {}
  old = C.get(sid, {})
  seen = sorted(set(old.get('seen', [])) | set(titles) | set(dd))
  drops = sorted(set(old.get('drop', [])) | set(dd))
  C[sid] = {'seen': seen, 'drop': drops, 'keep_n': len(titles) - len(dd), 'query': a.get('query'), 'note': note or old.get('note', ''),
            'by': by or old.get('by', ''), 'date': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}
  json.dump(C, open(CHECKS, 'w'), indent=1, sort_keys=True)
  print('REF_CHECKED', sid, 'kept', len(titles) - len(dd), 'dropped', len(dd), '(total dropped %d)' % len(drops))
  if len(titles) - len(dd) < int(os.environ.get('REF_MIN_KEPT', '8')): print('REF_TOO_FEW', sid, ': fix the query (oi:/met:/better words), then audit again')

def sheet(S, out, ids):
  sys.path.insert(0, HERE)
  import numpy as np
  from PIL import Image, ImageDraw, ImageFont
  import photo_ref as pr
  os.makedirs(out, exist_ok=True)
  try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
  except Exception: font = ImageFont.load_default()
  MINPX = int(os.environ.get('REF_MIN_PX', '320'))
  caps = ['a real photograph of the object', 'a drawing, diagram, patent or illustration', 'a 3D render or computer graphics image',
          'a small scale model or toy', 'text, a label or a document', 'people or hands filling the picture', 'a museum display case or shop shelf with many things']
  T = pr.temb(caps)
  for s in S:
    if ids and str(s['id']) not in ids: continue
    pr._deadline[0] = time.time() + float(os.environ.get('COMMONS_BUDGET_S', '30'))
    g = pr.gather(s); ims, used = g['ims'], g['used']
    if not ims: print('REF_AUDIT', s['id'], 'no refs'); continue
    P = g.get('P')
    if P is None: P = pr.emb(ims)
    Pn = P / np.linalg.norm(P, axis=1, keepdims=True)
    sc = 100 * Pn @ T.T; pp = np.exp(sc - sc.max(1, keepdims=True)); pp /= pp.sum(1, keepdims=True)
    c = Pn.mean(0); loo = np.array([Pn[i] @ ((c * len(Pn) - Pn[i]) / max(1, len(Pn) - 1)) for i in range(len(Pn))])
    med = np.median(loo); mad = 1.4826 * np.median(np.abs(loo - med)) + 1e-6
    refs = []
    for i, (im, t) in enumerate(zip(ims, used)):
      fl = []
      w, h = im.size
      if min(w, h) < MINPX: fl.append('small %dpx' % min(w, h))
      a = np.asarray(im.convert('RGB').resize((64, 64)), np.float32) / 255
      if float((a.max(2) - a.min(2)).mean()) < 0.06: fl.append('grey')
      k = int(np.argmax(pp[i]))
      if k: fl.append(caps[k].split(',')[0].replace('a ', '', 1) + ' %.0f%%' % (100 * pp[i, k]))
      z = (loo[i] - med) / mad
      if z < -2: fl.append('odd one out z%.1f' % z)
      refs.append({'n': i + 1, 'title': t, 'px': [w, h], 'flags': fl})
    TW, TH, COLS = 300, 230, 6
    rows = (len(ims) + COLS - 1) // COLS
    S_ = Image.new('RGB', (COLS * TW, rows * (TH + 44) + 34), (20, 20, 20)); d = ImageDraw.Draw(S_)
    d.text((8, 8), '%s  |  query: %s  |  %d refs judge this item (after filters + earlier eye drops)' % (s['id'], s['query'][:110], len(ims)), fill=(255, 255, 255), font=font)
    for i, im in enumerate(ims):
      x, y = (i % COLS) * TW, 34 + (i // COLS) * (TH + 44)
      t_ = im.convert('RGB').copy(); t_.thumbnail((TW - 6, TH - 6)); S_.paste(t_, (x + (TW - t_.width) // 2, y + (TH - t_.height) // 2))
      d.rectangle([x + 2, y + 2, x + 34, y + 22], fill=(0, 0, 0)); d.text((x + 6, y + 4), str(i + 1), fill=(255, 255, 0), font=font)
      d.text((x + 4, y + TH + 2), re.sub(r'^File:', '', used[i])[:44], fill=(200, 200, 200), font=font)
      if refs[i]['flags']: d.text((x + 4, y + TH + 20), '; '.join(refs[i]['flags'])[:46], fill=(255, 110, 90), font=font)
    S_.save(os.path.join(out, '%s_refs.jpg' % s['id']), quality=85)
    json.dump({'id': s['id'], 'query': s['query'], 'refs': refs, 'relevance_dropped': g.get('dropped', [])}, open(os.path.join(out, '%s_refs.json' % s['id']), 'w'), indent=1)
    print('REF_AUDIT', s['id'], len(ims), 'refs, flagged', sum(1 for r in refs if r['flags']), '->', os.path.join(out, '%s_refs.jpg' % s['id']), flush=True)

if __name__ == '__main__':
  a = sys.argv[1:]
  if a and a[0] == '--record':
    out, sid = a[1], a[2]; drop, note, by = [], '', ''
    i = 3
    while i < len(a):
      if a[i] == '--drop': drop = a[i + 1].split(','); i += 2
      elif a[i] == '--note': note = a[i + 1]; i += 2
      elif a[i] == '--by': by = a[i + 1]; i += 2
      else: i += 1
    record(out, sid, drop, note, by)
  else:
    sheet(json.load(open(a[0])), a[1], set(a[2:]))
