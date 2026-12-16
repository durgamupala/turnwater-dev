#!/usr/bin/env python3
"""Static checks for the pipeline bugs that cost pod runs again and again (LESSONS.md).

Usage: python3 tools/pipes/qa/lint_pipes.py [PATH ...]   (default tools/pipes). Exit 1 on any ERROR.

Rules (each one hit us at least twice):
  E1 code-in-comment   a '#' comment followed by '; stmt' or '= ' code that was meant to run (assemble.py x2,
                       craft roughness floor, sail modifier_apply, foam link). Flags '# ...; name = ...' and
                       '# ... ; bpy.ops...' style tails, and a call glued onto the comment's last word
                       ('# ... its bulge.save(path)', space stars.py: the images were never written).
  E2 heredoc           '<<'TAG'' opened in a shell script without a line that is exactly TAG (vehicles23-25 'PY; grep').
  E3 py-compile        every .py compiles (Blender exits 0 on SyntaxError).
  E4 pipe-status       '... | cut ... || echo FAIL': the pipe's status is the last command's, so a crashed build
                       looks fine (props quern qlab7/8). '| grep MARKER || FAIL' is fine (grep fails without it).
  E5 bump-scale        a Bump node given a literal Distance below 0.05 (or a _detail(..., dist=...) caller relying on
                       one): Blender's Bump MULTIPLIES Height by Distance, so heights written in metres at Distance
                       0.002-0.004 bake to micrometres, a flat normal map (vehicles bakedetail, 16 Dec: tread, buttoned
                       leather, honeycomb, seams, chips all baked flat). Heights in metres -> Distance 1.0. A Height that
                       is a 0..1 factor with Distance as its amplitude is fine: mark the line '# bump-units: fac'.
  W1 dup-helper        recipes_*.py / forms*.py files that exec into one namespace defining the same top-level
                       function twice (household _wood()).
  W3 premult-resize    a file that handles premultiplied/alpha-weighted RGBA ('premult', 'associated', 'RGBa')
                       resizing RGBA with Pillow: Pillow treats RGBA as straight alpha (premultiplies, filters, divides
                       again), so premultiplied data gets bright specks and ghost boxes (effects 12 Dec). Resize each
                       channel as 'L' (effects/backplate.resize_premult). Straight-alpha renders (scatter/cards) are fine.
  W2 clip-start        a Blender camera created/used without setting clip_start (rat control, small crops).
  S1-S7, SC, M1-M2     shell scripts (heredoc Python, argv/env that never reach the code, broken continuations,
                       blender args without '--', rm -rf on an empty var, DONE markers without set -e, shellcheck) and
                       .mjs tools (node --check, eslint): see lint_more.py. Scripts that use agole are skipped there.
  LINT_STRICT=1        WARN lines also fail (exit 1).
"""
import ast, os, re, sys, py_compile, tempfile
ERR, WARN = [], []
# words that look like code, not prose, after '; ' inside a comment
CODE_TAIL = re.compile(r'#[^\n]*?;\s*(?:[A-Za-z_][\w\.\[\]\'"]*\s*(?:[+\-*/]?=)(?!=)|bpy\.|bm\.|bmesh\.|return\b|if .*:|for .* in .*:|[A-Za-z_]\w*\((?:[^)]|\n)*\)\s*$)')
def py_comment_code(path, src):
  try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lint_more
    for ln, tail in lint_more.comment_code(src): ERR.append(f'{path}:{ln}: E1 code after a comment will never run: ...{tail[:70]}')
    return
  except ImportError: pass
  return py_comment_code_old(path, src)
def py_comment_code_old(path, src):
  try: toks = __import__('tokenize').generate_tokens(iter(src.splitlines(True)).__next__); toks = list(toks)
  except Exception: return
  import tokenize
  for t in toks:
    if t.type != tokenize.COMMENT: continue
    c = t.string
    if c.startswith('#!') or 'noqa' in c or 'lint:ok' in c: continue
    if not t.line[:t.start[1]].strip(): continue   # whole-line comments are docs/examples; the bug is a TRAILING comment
    body = c[1:]
    # a semicolon chain inside a comment that parses as Python statements = swallowed code
    if ';' not in body: continue
    tail = body.split(';', 1)[1].strip()
    if not tail or tail[0] in ')]}': continue
    try:
      tree = ast.parse(tail)
    except SyntaxError:
      continue
    if tree.body and all(isinstance(s, (ast.Assign, ast.AugAssign, ast.Return, ast.If, ast.For, ast.With, ast.Delete, ast.Import, ast.ImportFrom)) or
                         (isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)) for s in tree.body):
      ERR.append(f'{path}:{t.start[0]}: E1 code after a comment will never run: ...;{tail[:70]}')
def sh_checks(path, src):
  lines = src.splitlines()
  for i, l in enumerate(lines):
    s = l.strip()
    if s.startswith('#'): continue
    for m in re.finditer(r"<<-?\s*['\"]?(\w+)['\"]?", l):
      tag = m.group(1)
      if l[:m.start()][-1:] in ('"', "'"): continue   # "<<'PY'" as a string (grep -c "<<'PY'"), not a heredoc
      if not any(x.strip() == tag if l.split('<<')[1].startswith('-') else x == tag for x in lines[i + 1:]):
        bad = [j + 1 for j, x in enumerate(lines[i + 1:], i + 1) if x.startswith(tag) and x != tag]
        ERR.append(f'{path}:{i+1}: E2 heredoc <<{tag} never closed by a line that is exactly {tag}' + (f' (line {bad[0]} starts with it)' if bad else ''))
    for seg in re.split(r';\s', l):
      m4 = re.search(r'\|\s*(\w+)[^|]*\|\|\s*(.*)$', seg)
      # '... | grep MARK || FAIL' is a marker test (fine); '... | cut/tail/head/tee || FAIL' never fails
      if m4 and m4.group(1) in ('cut', 'tail', 'head', 'tee', 'sed', 'awk') and not m4.group(2).startswith('true') and 'pipefail' not in src:
        ERR.append(f'{path}:{i+1}: E4 the || branch can never run (status is {m4.group(1)}\'s): {s[:90]}')
def dup_helpers(paths):
  groups = {}
  for p in paths:
    b = os.path.basename(p)
    if re.match(r'(recipes_|forms_).*\.py$', b): groups.setdefault(os.path.dirname(p), []).append(p)
  for d, ps in groups.items():
    seen = {}
    for p in sorted(ps):
      try: tree = ast.parse(open(p).read())
      except SyntaxError: continue
      for n in tree.body:
        if isinstance(n, ast.FunctionDef):
          if n.name in seen and seen[n.name] != p:
            WARN.append(f'{p}:{n.lineno}: W1 {n.name}() also defined in {seen[n.name]} (exec into one namespace: the later one wins)')
          seen.setdefault(n.name, p)
def clip_check(path, src):
  if 'bpy.data.cameras.new' in src or 'camera_add' in src:
    if 'clip_start' not in src:
      WARN.append(f'{path}: W2 makes a camera but never sets clip_start (small subjects get cut: set min(0.1, 0.02*distance))')
BUMP_DIST = re.compile(r"""(?:inputs\[['"]Distance['"]\]|\.distance)\s*\.default_value\s*=\s*([0-9]*\.?[0-9]+(?:e-?\d+)?)\s*(?:[;#\n]|$)""")
def bump_scale(path, src):
  lines = src.split('\n')
  for i, l in enumerate(lines):
    if 'Bump' not in l and not any('Bump' in x for x in lines[max(0, i - 2):i]): continue
    if 'bump-units: fac' in l: continue
    code = l.split('#', 1)[0] + '\n'
    for m_ in BUMP_DIST.finditer(code):
      if float(m_.group(1)) < 0.05:
        ERR.append(f'{path}:{i+1}: E5 Bump Distance {m_.group(1)}: Blender multiplies Height by Distance, so metre heights bake to nothing; use 1.0 with heights in metres (a 0..1 Fac with Distance as its amplitude: mark the line # bump-units: fac)')
PREMULT_WORDS = re.compile(r'[Pp]remult|[Aa]ssociated alpha|\bRGBa\b')
def premult_resize(path, src):
  if not PREMULT_WORDS.search(src): return
  for i, l in enumerate(src.split('\n')):
    code = l.split('#', 1)[0]
    if '.resize(' in code and ("'RGBA'" in code or '"RGBA"' in code or 'fromarray(' in code) and "'L'" not in code:
      WARN.append(f'{path}:{i+1}: W3 RGBA Pillow resize in a file with premultiplied data: resize per channel as L (resize_premult) if this array is premultiplied')
def main(roots):
  files = []
  for r in roots:
    if os.path.isfile(r): files.append(r); continue
    for dp, dn, fn in os.walk(r):
      dn[:] = [d for d in dn if d not in ('.git', 'node_modules', '__pycache__', 'tex2k', 'testdata')]
      files += [os.path.join(dp, f) for f in fn]
  pys = [f for f in files if f.endswith('.py')]
  for f in pys:
    src = open(f, errors='replace').read()
    try: py_compile.compile(f, cfile=os.path.join(tempfile.gettempdir(), 'lint_pipes.pyc'), doraise=True)
    except py_compile.PyCompileError as e: ERR.append(f'{f}: E3 does not compile: {str(e).splitlines()[-1][:120]}')
    py_comment_code(f, src); clip_check(f, src); premult_resize(f, src); bump_scale(f, src)
  for f in files:
    if f.endswith('.sh'): sh_checks(f, open(f, errors='replace').read())
  dup_helpers(pys)
  NOTE = []
  try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lint_more
    nsh, nmjs = lint_more.run(files, ERR, WARN, NOTE)
  except ImportError: nmjs = 0; NOTE.append('lint_more.py missing: shell/.mjs rules skipped')
  for e in ERR: print('ERROR', e)
  for w in WARN: print('WARN ', w)
  for n in NOTE: print('NOTE ', n)
  print(f'lint_pipes: {len(pys)} py, {sum(f.endswith(".sh") for f in files)} sh, {nmjs} mjs, {len(ERR)} errors, {len(WARN)} warnings')
  return 1 if ERR or (WARN and os.environ.get('LINT_STRICT')) else 0
if __name__ == '__main__':
  sys.exit(main(sys.argv[1:] or ['tools/pipes']))
