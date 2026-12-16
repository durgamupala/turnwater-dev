#!/bin/bash
# CPU photo pre-check (13 Dec, coordinator: pre-check on CPU, send only passers to pods). Same photo_ref.py verdict as a
# pod (CLIP ViT-L/14 on CPU, ~10 s load, a few s per image), references from EVERY pod's pushed refcache (sparse agole
# clone, ~3 GB, refreshed when older than REFCACHE_MAX_AGE_S) so no Commons/Openverse/Open Images rate limits.
#   bash tools/pipes/qa/precheck.sh SUBJECTS.json OUT_DIR      (SUBJECTS = the same list a pod job gives photo_ref.py)
# Writes OUT_DIR/photo_ref.json + sheets + OUT_DIR/precheck.txt ('PASS id' / 'FIX id realness_z issues' /
# 'NO_REFS id' / 'INVALID id floating': RENDER.grounding.json from prop_shot), prints PRECHECK_PASS <ids>, and exits 0. Queue only PASS (and NO_REFS: refs only a pod can fetch).
# A CPU pass is a pre-check, not the verdict: the pod run (GPU render + fresh refs) still decides.
set -e
Q=$(cd "$(dirname "$0")" && pwd)
ENV=${CLIP_ENV:-/tmp/clipenv}
if ! $ENV/bin/python -c 'import torch, open_clip, PIL, numpy' 2>/dev/null; then
  python3 -m venv $ENV && $ENV/bin/pip -q install torch open_clip_torch pillow numpy scipy
fi
RC=${REFCACHE_ROOT:-/tmp/refcache_agole}
if [ ! -d $RC/.git ]; then
  mkdir -p $RC && ( cd $RC && git init -q && git remote add origin https://github.com/durgamupala/agole && git config core.sparseCheckout true && git config gc.auto 0 \
    && printf '/pipes/*/results/refcache/\n' > .git/info/sparse-checkout )
fi
if [ ! -f $RC/.stamp ] || [ $(( $(date +%s) - $(stat -c %Y $RC/.stamp) )) -gt ${REFCACHE_MAX_AGE_S:-3600} ]; then
  ( cd $RC && git fetch -q --depth 1 --filter=blob:none origin ${REFCACHE_BRANCH:-claude/project-thread-hukg42} && git checkout -q -f FETCH_HEAD && touch .stamp ) \
    || echo "PRECHECK refcache refresh failed: using what is there"
fi
mkdir -p "$2"
REFCACHE_GLOB="$RC/pipes/*/results/refcache" COMMONS_BUDGET_S=${COMMONS_BUDGET_S:-60} $ENV/bin/python "$Q/photo_ref.py" "$1" "$2"
python3 - "$2/photo_ref.json" "$2/precheck.txt" "$1" <<'PY'
import json, sys, re
r = json.load(open(sys.argv[1])); out = []; ok = []
# 14 Dec: prop_shot writes RENDER.grounding.json; a floating grounded subject (no settle, < CONTACT_MIN contact points) is
# INVALID whatever it scored (nature thread: a goat 1 m above its shadow scored -2.5)
import os
S = {s_.get('id'): s_ for s_ in json.load(open(sys.argv[3]))} if len(sys.argv) > 3 else {}
def floating(k):
  for p_ in (S.get(k) or {}).get('renders', []):
    g_ = p_ + '.grounding.json'
    if os.path.exists(g_):
      d_ = json.load(open(g_))
      if d_.get('floating'): return 'settle %s contact_pts %s' % (d_.get('settle_m'), d_.get('contact_pts'))
  return None
def offframe(k):   # 15 Dec: prop_shot writes RENDER.frame.json; a render that barely shows the subject judges nothing
  for p_ in (S.get(k) or {}).get('renders', []):
    f_ = p_ + '.frame.json'
    if os.path.exists(f_):
      d_ = json.load(open(f_))
      if d_.get('in_frame', 1) < float(os.environ.get('FRAME_MIN_IN', '0.3')) or d_.get('frame_cover', 1) < float(os.environ.get('FRAME_MIN_COVER', '0.01')):
        return 'subject off frame: in_frame %s cover %s in %s' % (d_.get('in_frame'), d_.get('frame_cover'), os.path.basename(p_))
  return None
for k, v in r.items():
  if not isinstance(v, dict): continue
  vd = v.get('verdict', '?'); fl = floating(k) or offframe(k)
  if fl: out.append('INVALID %s %s: fix placement/pose/camera, then re-run' % (k, fl if fl.startswith('subject off') else 'floating (%s)' % fl)); continue
  # 15 Dec owner: a pass judged against photos nobody has looked at is not a pass (qa/ref_audit.py + qa/ref_checks.json)
  if vd == 'PASS' and not v.get('refs_checked') and os.environ.get('REF_REQUIRE_CHECKED', '1') != '0':
    out.append('UNCHECKED_PASS %s refs not eye-checked (%d unseen): run qa/ref_audit.py, look, record, re-run' % (k, len(v.get('refs_unchecked', [])))); continue
  if vd == 'PASS': ok.append(k); out.append('PASS %s' % k)
  elif vd == 'NO_REFS': out.append('NO_REFS %s' % k)
  else:
    rs = v.get('results') or v.get('renders') or []
    cb_ = os.path.basename((S.get(k) or {}).get('control') or '')   # report OUR best render, not the real-scan control's
    cs_ = re.sub(r'\.v\d+(\.[A-Za-z]+)$', r'\1', cb_)
    rs = [x for x in rs if not isinstance(x, dict) or (os.path.basename(x.get('render', '')) != cb_ and x.get('view_group') != cs_)] or rs
    b = max(rs, key=lambda x: x.get('realness_z', -99)) if rs and isinstance(rs, list) and isinstance(rs[0], dict) else {}
    out.append('FIX %s %s %s%s' % (k, b.get('realness_z', '?'), '' if v.get('refs_checked') else '[refs not eye-checked: audit before tuning] ', '; '.join(b.get('issues', []))[:200]))
open(sys.argv[2], 'w').write('\n'.join(out) + '\n'); print('\n'.join(out)); print('PRECHECK_PASS', ' '.join(ok))
PY
