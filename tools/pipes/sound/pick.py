"""Per cue, keep the better of our two routes (synth vs built from real recordings): a route that passes every gate
beats one that doesn't; between equals, the smaller CLAP distance to the held-out real recordings wins.
python pick.py cues.json FINAL ROUTE_DIR [ROUTE_DIR ...] -> FINAL/<cue>/*, FINAL/gates.json, FINAL/clap.json, FINAL/routes.json"""
import json, os, sys, glob, shutil
cues = json.load(open(sys.argv[1]))['cues']; F = sys.argv[2]; routes = sys.argv[3:]; os.makedirs(F, exist_ok=True)
G, C, W = {}, {}, {}
NOCLAP = os.environ.get('NO_CLAP') == '1'  # CPU pre-check (precheck.sh): CLAP runs on pods only, so it is not counted here
for c in cues:
  best = None
  for r in routes:
    if not glob.glob('%s/%s/*.wav' % (r, c['id'])): continue
    g = (json.load(open(r + '/gates.json')) if os.path.exists(r + '/gates.json') else {}).get(c['id'], {})
    cl = (json.load(open(r + '/clap.json')) if os.path.exists(r + '/clap.json') else {}).get(c['id'], {})
    ok = bool(g.get('pass_technical') and g.get('pass_real') and (NOCLAP or (cl and not cl.get('fails'))))
    nf = len(g.get('technical', [])) + len(g.get('real', [])) + (0 if NOCLAP else len(cl.get('fails', ['no clap'])))
    key = (ok, -nf, -(9 if cl.get('dist') is None else cl['dist']))  # a distance of 0.0 is the closest, not missing
    if best is None or key > best[0]: best = (key, r, g, cl)
  if not best: continue
  _, r, g, cl = best; d = F + '/' + c['id']; shutil.rmtree(d, ignore_errors=True); shutil.copytree(r + '/' + c['id'], d)
  G[c['id']], C[c['id']], W[c['id']] = g, cl, {'route': os.path.basename(r.rstrip('/')), 'pass': best[0][0]}
json.dump(G, open(F + '/gates.json', 'w'), indent=1); json.dump(C, open(F + '/clap.json', 'w'), indent=1); json.dump(W, open(F + '/routes.json', 'w'), indent=1)
for k, v in W.items(): print('%-20s %-6s %s' % (k, v['route'], ('PRECHECK_PASS' if NOCLAP else 'PASS') if v['pass'] else 'fail'))
