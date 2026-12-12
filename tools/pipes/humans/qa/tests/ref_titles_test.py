# Planted-fault test for the people photo-bar title filter (hybrid/cast.json photo_not.not_title): of the 80-odd titles
# humans2 used as "real" references, nudes, paintings and archive studio prints must be dropped; at most a few
# unmarked artworks may slip past the title filter (photo_ref's CLIP 'not' captions catch those on the pod).
#   python3 ref_titles_test.py
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__))
NT = json.load(open(os.path.join(H, '..', '..', 'hybrid', 'cast.json')))['photo_not']['not_title']
T = json.load(open(os.path.join(H, 'bad_ref_titles.json')))['titles']
left = [t for t in T if not any(w in t.lower() for w in NT)]
must = [t for t in left if any(w in t.lower() for w in ('naked', 'nude', 'unclothed', 'oil on canvas', 'wellcome', 'lccn', 'tintype'))]
ok = not must and len(left) <= 0.25 * len(T)
print('REF_TITLES_TEST', 'PASS' if ok else 'FAIL', '%d of %d titles left' % (len(left), len(T)), must[:3]); sys.exit(0 if ok else 1)
