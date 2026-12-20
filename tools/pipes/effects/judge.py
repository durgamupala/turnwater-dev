# Judge one baked effect against real footage of the same phenomenon (the bar is real video, not our taste):
#   1. motion + colour stats (measure.py) inside the spread of real clips (per-kind list in measure.JUDGED)
#   2. CLIP: our clip is as typical as the real clips are of each other (clip-level, leave-one-out), and reads as
#      footage rather than CGI as much as real clips do (realness z, as qa/photo_ref.py)
#   3. bar sanity: each real clip judged against the other real clips must mostly pass (else the bar is wrong, not us)
#   python3 judge.py EFFECTS.json ID FX_DIR REAL_DIR       -> FX_DIR/verdict.json + FX_DIR/sheet.jpg
import sys, os, json, glob, numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import measure
SPARSE_KINDS = {'sparks', 'embers', 'debris', 'lightning', 'rain', 'splash'}
SPEC, ID, FD, RD = sys.argv[1:5]
E = next(e for e in json.load(open(SPEC))['effects'] if e['id'] == ID); kind = E['kind']; J = E.get('judge', {})
ours_fr = sorted(glob.glob(os.path.join(FD, 'shot', '*.png'))); fps = json.load(open(os.path.join(FD, 'fx_meta.json')))['fps']
ft = json.load(open(os.path.join(RD, ID, 'footage.json'))); clips = ft['clips']
ours = measure.measure(ours_fr, fps, kind)
# CLIP sees our effect IN CONTEXT (flipbook over a real Poly Haven photo plate, as the game composites it): real
# footage always has a scene around the fire/smoke, an isolated card on black reads as 'a black image' (backplate.py)
clip_fr = ours_fr
if J.get('context'):
  try:
    import backplate; base = None
    if J['context'].get('base_effect'):
      # ride on another effect baked in the same results dir (its flipbook and its own context: plate, bed, card)
      bid = J['context']['base_effect']; bd = os.path.join(os.path.dirname(FD.rstrip('/')), bid, 'flip')
      bE = next(e for e in json.load(open(SPEC))['effects'] if e['id'] == bid)
      if os.path.isdir(bd): base = (bd, bE['judge']['context'])
      else: print('BASE_MISSING', ID, 'rides on', bid, '(not baked in this run): judged alone', flush=True)
    clip_fr = backplate.context_frames(os.path.join(FD, 'flip'), os.path.join(FD, 'ctx'), J['context'], base=base)
  except Exception as ex: print('context plate failed, judging on black:', ex, flush=True)
issues = []; V = {'id': ID, 'kind': kind, 'real_clips': [{'title': c['title'], 'page': c['page']} for c in clips]}
if clip_fr is not ours_fr:
  # the effect must be big enough in its context view for CLIP to be judging IT (real footage frames the event)
  # dense media (fire, smoke, steam, dust, explosion): frame-averaged coverage; sparse ones (points, a channel, a
  # sheet of drops): the extent of the event in the view
  fl_ = sorted(glob.glob(os.path.join(FD, 'flip', '*.png'))); sparse = kind in SPARSE_KINDS
  vs = (backplate.visible_extent if sparse else backplate.visible_share)(fl_, J['context']); vmin = J.get('visible_min', 0.05 if sparse else 0.02)
  V['visible_share'] = {'value': round(vs, 4), 'min': vmin, 'measure': 'extent' if sparse else 'coverage', 'pass': vs >= vmin}
  if vs < vmin: issues.append('effect too small in its context view (%s %.1f%% of the frame, need %.0f%%): CLIP would judge the plate' % ('extent' if sparse else 'coverage', vs * 100, vmin * 100))
def photo_subject_spec(ID, E):
  # one effect's photo-bar subject in photo_ref's SUBJECTS format (also what qa/ref_audit.py is given: effects_subjects.py)
  J = E['judge']
  return {'id': ID, 'query': J['photo_query'], 'n': int(J.get('photo_n', 30)), 'subject': J.get('photo_subject', J.get('subject', E.get('catalog', ID))),
          'not': J.get('photo_not', []), 'not_title': J.get('photo_not_title', [])}
PHOTO_BAR = len(clips) < 3 and bool(J.get('photo_query'))
if len(clips) < 3 and not PHOTO_BAR: issues.append('only %d real clips (need 3+): bar not trustworthy' % len(clips))
ok, st = measure.judge(ours, clips, kind); V['stats'] = st
for k, v in st.items():
  if v.get('pass') is False: issues.append('%s %.3g outside real %.3g..%.3g' % (k, v['ours'], v['real_min'], v['real_max']))
# bar sanity: leave-one-out over real clips
self_ok = [measure.judge(c, [d for d in clips if d is not c], kind)[0] for c in clips] if len(clips) >= 3 else []
V['real_self_pass'] = round(float(np.mean(self_ok)), 2) if self_ok else None
# photo bar fallback: when footage can't be fetched (Commons rate-limits the pods; 12 Dec flint_sparks, embers,
# lightning, dust_puff got 0 clips), judge the stills by CLIP against real PHOTOS of the phenomenon (Open Images
# human-verified labels via qa/photo_ref.py, 'oil:Sparkler | oil:Lightning'): typicality rank + realness z, same
# measures as the photo bar of every other pipeline. Motion stats are then reported unjudged (V['bar'] says so).
if PHOTO_BAR:
  V['bar'] = 'photos (no footage: motion not judged)'
  try:
    sys.path.insert(0, os.path.join(HERE, '..', 'qa')); sys.path.insert(0, os.environ.get('FX_PHOTO_REF_DIR', os.path.join(HERE, '..', 'qa'))); import photo_ref as PR   # tests stub it
    if os.environ.get('FX_KEPT_REFS') == '1' and hasattr(PR, 'gather'): import kept_refs; kept_refs.patch(PR)   # CPU: eye-checked refs from the pod refcache
    subj = J.get('subject', E.get('catalog', ID))
    SUBJ = photo_subject_spec(ID, E)
    if hasattr(PR, 'gather'):
      # the shared reference set (photo_ref.gather): same search, title filters, eye-check drops from qa/ref_checks.json
      # (15 Dec owner: bad real photos steer the build) and relevance gate as qa/ref_audit.py shows on its sheet
      g_ = PR.gather(SUBJ); titles = list(g_.get('used', [])); dropped = list(g_.get('dropped', []))
      P = g_.get('P')
      if P is None or 'no_refs' in g_: P = np.zeros((0, 768)); titles = []
      eye_ = g_.get('eye') or {}
      V['refs_checked'] = bool(titles) and set(titles) <= set(eye_.get('seen', []))
    else:
      ims = []; titles = []
      for t, u in PR.commons(J['photo_query'], int(J.get('photo_n', 30))):
        try: ims.append(PR.fetch(u)); titles.append(t)
        except Exception as ex_: print('PHOTO_SKIP', t[:40], str(ex_)[:60], flush=True)
      P = PR.emb(ims) if ims else np.zeros((0, 768))
      if len(P): kk = PR.dedupe(P); P = P[kk]; titles = [titles[i] for i in kk]
      dropped = []
      if len(P):
        kk, dropped = PR.relevance(P, SUBJ, titles)
        P = P[kk]; titles = [titles[i] for i in kk]
    for t_, why_ in dropped: print('REF_DROP', ID, why_, '|', t_[:90], flush=True)
    V['photo_titles'] = titles; V['refs_dropped'] = [{'title': t_, 'why': w_} for t_, w_ in dropped]
    if len(P) < 8: raise RuntimeError('only %d on-topic real photos of %r' % (len(P), J['photo_query']))
    c = P.mean(0); ref = {'P': P, 'cn': c / np.linalg.norm(c), 'loo': np.array([P[i] @ ((c * len(P) - P[i]) / (len(P) - 1)) for i in range(len(P))]) / np.linalg.norm(c)}
    # a photo is a still OF the event: judge the 6 frames where the effect is most visible (13 Dec: lightning's even
    # spread included the dark frames between strokes, which no photo of lightning shows -> rank 0.07)
    fl6 = sorted(glob.glob(os.path.join(FD, 'flip', '*.png')))
    if len(fl6) == len(clip_fr) and len(fl6) > 6:
      en = [float((lambda a: (a[..., 3] * a[..., :3].max(-1)).mean())(np.asarray(Image.open(f_).convert('RGBA'), np.float32) / 255)) for f_ in fl6]
      top = sorted(np.argsort(en)[-6:]); pick = [clip_fr[int(i)] for i in top]
    else: pick = [clip_fr[int(i)] for i in np.linspace(0, len(clip_fr) - 1, 6)]
    oe = PR.emb([Image.open(p).convert('RGB') for p in pick]); om = oe.mean(0); om /= np.linalg.norm(om)
    sim = float(om @ ref['cn']); rank = float((ref['loo'] < sim).mean())
    T = PR.temb(['a photograph of %s' % subj, 'a 3D render of %s' % subj, 'a CGI visual effect of %s' % subj, 'a video game effect of %s' % subj, 'a digital painting of %s' % subj])
    rr = ref['P'] @ T[0] - (ref['P'] @ T[1:].T).mean(1); rm, rs = float(rr.mean()), float(rr.std() + 1e-4)
    rz = (float((oe @ T[0] - (oe @ T[1:].T).mean(1)).mean()) - rm) / rs
    V['clip'] = {'bar': 'photos', 'photos': int(len(ref['P'])), 'rank': round(rank, 2), 'sim': round(sim, 3), 'realness_z': round(rz, 2)}
    # control: the bare plate (a real photo) on the same realness scale. With few, very alike refs the scale's spread is
    # tiny and a real snowy-park photo alone scored z -10.9 (19 Dec), so an absolute z can't separate effect from plate.
    # The effect then has to keep the picture as real as the plate itself (within 1 z) instead.
    try:
      pp = os.path.join(FD, 'ctx', 'plate.jpg'); Image.fromarray((np.clip(backplate.context_plate({k: v for k, v in J['context'].items() if k not in ('bed_png', 'ground_tex')}), 0, 1) * 255).astype(np.uint8)).save(pp, quality=92)   # the control is the REAL photo only: our own hearth/ground props in it would let a CGI prop lower the bar (20 Dec)
      pe = PR.emb([Image.open(pp).convert('RGB')]); pz = float(((pe @ T[0] - (pe @ T[1:].T).mean(1)).mean() - rm) / rs); V['clip']['plate_realness_z'] = round(pz, 2)
    except Exception as ex: pz = None; print('plate realness failed:', ex, flush=True)
    if pz is not None and pz < J.get('realz_min', -2.5) and rz >= pz - 1.0:
      V['clip']['realness_vs_plate'] = round(rz - pz, 2); rz_ok = True
    else: rz_ok = rz >= J.get('realz_min', -2.5)
    if rank < J.get('rank_min', 0.2): issues.append('less typical than %d%% of real photos (CLIP)' % round((1 - rank) * 100))
    if not rz_ok: issues.append('reads as CGI, not a photo (realness z %+.1f%s)' % (rz, '' if pz is None else ', bare plate %+.1f' % pz))
  except Exception as ex:
    V['clip'] = {'note': 'photo bar failed: %s' % str(ex)[:120]}; issues.append('no real footage and no real photos: bar not trustworthy')
# CLIP
try:
  if PHOTO_BAR: raise StopIteration
  if not clips: raise ImportError('no real clips fetched')
  import torch, open_clip
  dev = 'cuda' if torch.cuda.is_available() else 'cpu'
  model, _, pre = open_clip.create_model_and_transforms('ViT-L-14-quickgelu', pretrained='openai', device=dev); model.eval(); tok = open_clip.get_tokenizer('ViT-L-14-quickgelu')
  def emb(paths):
    with torch.no_grad():
      x = torch.stack([pre(Image.open(p).convert('RGB')) for p in paths]).to(dev); e = model.encode_image(x).float(); return (e / e.norm(dim=-1, keepdim=True)).cpu().numpy()
  def temb(ts):
    with torch.no_grad():
      t = model.encode_text(tok(ts).to(dev)).float(); return (t / t.norm(dim=-1, keepdim=True)).cpu().numpy()
  def clip_mean(fr, k=6):
    pick = [fr[int(i)] for i in np.linspace(0, len(fr) - 1, k)]; e = emb(pick).mean(0); return e / np.linalg.norm(e), emb(pick)
  R = []; Rall = []
  for c in clips:
    fr = sorted(glob.glob(os.path.join(RD, ID, 'frames', c['tag'] + '_*.jpg'))); m, a = clip_mean(fr); R.append(m); Rall.append(a)
  R = np.array(R); o, oa = clip_mean(clip_fr)
  C = R.mean(0); loo = np.array([(R[i] @ ((C * len(R) - R[i]) / (len(R) - 1))) / np.linalg.norm((C * len(R) - R[i]) / (len(R) - 1)) for i in range(len(R))])
  sim = float(o @ C / np.linalg.norm(C)); rank = float((loo < sim).mean())
  subj = J.get('subject', E.get('catalog', ID))
  T = temb(['a video frame of %s' % subj, 'a 3D render of %s' % subj, 'a CGI visual effect of %s' % subj, 'a video game effect of %s' % subj, 'a digital painting of %s' % subj])
  rr = np.concatenate(Rall) @ T[0] - (np.concatenate(Rall) @ T[1:].T).mean(1); rm, rs = float(rr.mean()), float(rr.std() + 1e-4)
  ro = oa @ T[0] - (oa @ T[1:].T).mean(1); rz = (float(ro.mean()) - rm) / rs
  V['clip'] = {'rank': round(rank, 2), 'sim': round(sim, 3), 'real_loo_sim': [round(float(x), 3) for x in loo], 'realness_z': round(rz, 2)}
  if clip_fr is not ours_fr:
    # baseline: the same realness measure on the bare plate (no effect). If the plate alone already reads as CGI, the
    # fault is the plate/framing, not the effect (13 Dec: rain/snow sat at z -5 with the effect looking plausible)
    try:
      pp = os.path.join(FD, 'ctx', 'plate.jpg'); Image.fromarray((np.clip(backplate.context_plate(J['context']), 0, 1) * 255).astype(np.uint8)).save(pp, quality=92)
      pe = emb([pp]); pz = (float((pe @ T[0] - (pe @ T[1:].T).mean(1)).mean()) - rm) / rs; V['clip']['plate_realness_z'] = round(pz, 2)
      print('PLATE_REALNESS', ID, round(pz, 2), 'ours', round(rz, 2), flush=True)
    except Exception as ex: print('plate realness failed:', ex, flush=True)
  if rank < J.get('rank_min', 0.2): issues.append('less typical than %d%% of real clips (CLIP)' % round((1 - rank) * 100))
  if rz < J.get('realz_min', -2.5): issues.append('reads as CGI, not footage (realness z %+.1f)' % rz)
except StopIteration: pass
except ImportError as e:
  V['clip'] = {'note': 'open_clip not installed: %s' % e}; issues.append('CLIP check not run')
G = json.load(open(os.path.join(FD, 'atlas_gates.json'))) if os.path.exists(os.path.join(FD, 'atlas_gates.json')) else {}
V['atlas'] = G
for k, v in G.items():
  if isinstance(v, dict) and not v.get('pass', True): issues.append('game: %s %s' % (k, v))
MT = json.load(open(os.path.join(FD, 'fx_meta.json'))); Ph = MT.get('physics')
# shared real-world rules (qa/world_rules.py, owner 11 Dec): for effects, nothing goes through the ground
if MT.get('world'):
  V['world'] = MT['world']
  for k, v in MT['world'].items():
    if not v.get('pass', True): issues.append('world rule %s broken: %s' % (k, v))
Tr = MT.get('transition')
if Tr:
  V['transition'] = {k: v for k, v in Tr.items() if k not in ('light', 'soot_T_K')}
  if not Tr['pass']: issues.append('fire-to-smoke off: %s (largest one-frame drop %s of peak, fade %s frames, R/G step %s, glow out at %s K)' % (
    ', '.join(k for k, v in (Tr.get('checks') or {}).items() if not v) or Tr.get('why', '?'), Tr.get('max_drop'), Tr.get('fade_frames'), Tr.get('rg_step'), Tr.get('glow_out_K')))
if Ph:
  V['physics'] = Ph
  if not Ph['pass']: issues.append('fire physics off: height %.2f m vs Heskestad %.2f, puffing %.1f Hz vs law %.1f' % (Ph['flame_h_m'], Ph['heskestad_m'], Ph['puff_hz'], Ph['puff_law_hz']))
V['ours'] = {k: v for k, v in ours.items() if not isinstance(v, list)}; V['issues'] = issues; V['verdict'] = 'PASS' if not issues else 'FIX'
json.dump(V, open(os.path.join(FD, 'verdict.json'), 'w'), indent=1)
# sheet: ours on top, three real clips below, 6 frames each, same height
H = 200; rows = [('OURS ' + ID, ours_fr)] + ([('OURS IN CONTEXT', clip_fr)] if clip_fr is not ours_fr else []) + [('REAL ' + c['title'][5:60], sorted(glob.glob(os.path.join(RD, ID, 'frames', c['tag'] + '_*.jpg')))) for c in clips[:3]]
cells = []
for lab, fr in rows:
  pick = [fr[int(i)] for i in np.linspace(0, len(fr) - 1, 6)] if fr else []
  cells.append((lab, [Image.open(p).convert('RGB') for p in pick]))
Wc = max(int(im.width * H / im.height) for _, ims in cells for im in ims) if cells else H
S = Image.new('RGB', (Wc * 6, (H + 22) * len(cells) + 30), (16, 16, 16)); d = ImageDraw.Draw(S)
for r, (lab, ims) in enumerate(cells):
  d.text((6, r * (H + 22) + 4), lab, fill=(255, 255, 255))
  for k, im in enumerate(ims): S.paste(im.resize((int(im.width * H / im.height), H)), (k * Wc, r * (H + 22) + 20))
d.text((6, S.height - 24), '%s  %s  %s' % (ID, V['verdict'], '; '.join(issues)[:220]), fill=(255, 220, 120))
S.save(os.path.join(FD, 'sheet.jpg'), quality=90)
print('VERDICT', ID, V['verdict'], json.dumps(V.get('clip')), '|', '; '.join(issues))
