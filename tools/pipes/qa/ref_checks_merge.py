"""Union qa/ref_checks.json from every pipeline branch into this checkout's copy (15 Dec ref audit: each thread records
eye checks on its own branch; hukg42 holds the shared file). seen/drop are unioned per item, other fields from the
newest record. Usage: python3 ref_checks_merge.py [origin/claude/project-thread-xxx ...]  (default: every remote
claude/project-thread-* and duet/* branch that has the file)"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(HERE, 'ref_checks.json'); REL = 'tools/pipes/qa/ref_checks.json'
def git(*a): return subprocess.run(['git'] + list(a), capture_output=True, text=True, cwd=HERE).stdout
br = sys.argv[1:] or [b.strip() for b in git('branch', '-r').splitlines() if ('/claude/project-thread-' in b or '/duet/' in b) and '->' not in b]
A = json.load(open(P)) if os.path.exists(P) else {}; changed = []
for b in br:
  t = git('show', '%s:%s' % (b, REL))
  if not t.strip(): continue
  try: B = json.loads(t)
  except Exception: print('REF_MERGE_BAD', b); continue
  for k, v in B.items():
    o = A.get(k)
    if o == v: continue
    if o:
      w = dict(v if v.get('date', '') >= o.get('date', '') else o)
      w['seen'] = sorted(set(o.get('seen', [])) | set(v.get('seen', []))); w['drop'] = sorted(set(o.get('drop', [])) | set(v.get('drop', [])))
      if w == o: continue
      v = w
    A[k] = v; changed.append('%s<-%s' % (k, b.split('/')[-1]))
json.dump(A, open(P, 'w'), indent=1, sort_keys=True); print('REF_MERGE', len(A), 'items; changed:', ' '.join(changed) or 'none')
