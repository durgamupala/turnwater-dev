#!/usr/bin/env python3
"""Shell script and .mjs checks for lint_pipes.py (Duet shared-lint, 12 Dec). Stdlib only; shellcheck, node and eslint
are used when they are on PATH and reported as skipped when not, so the same check runs on a bare pod.

Scripts that mention agole are skipped (they reach the private output repo; Wavecairn asked for the agole-free ones).

Shell (.sh), ERROR = a real bug, WARN = look at it:
  S0 bash-n          ERROR  bash -n: the script does not parse (it stops at that line on the pod)
  S1 heredoc-py      ERROR  the Python inside 'python3 - ... <<TAG' ($PY, ${PY:-python3} too) does not compile (E3
                            never saw it: it is not a .py), e.g. a list's closing '})' left inside a comment
  S2 heredoc-argv    ERROR  the heredoc reads sys.argv[N] but the command passes fewer arguments (IndexError on the pod)
                     WARN   the command passes an argument the heredoc never reads (it never reaches the code)
  S3 heredoc-env     WARN   'NAME=... python3 - <<TAG' or 'NAME=... python3 x.py' sets NAME but the code never reads it
  S4 continuation    ERROR  '\\' followed by spaces, or a '\\' line followed by a blank/comment line: the command ends
                            there and the next line's arguments never reach it (they run as a command of their own)
  S5 blender-args    WARN   'blender ... -P x.py ARGS' without '--': ARGS go to Blender, not to the script
  S6 rm-empty        ERROR  'rm -rf $X', '$X/' or '$X/*' where X can be empty (a positional, or set from one) and the
                            script has no 'set -u' and no ${X:?} guard: an empty X deletes from the root or cwd
  S7 done-marker     WARN   no 'set -e', and the script ends by printing a DONE/OK marker after unchecked steps: the
                            marker prints even when every step failed (run_decals.sh DECALS_DONE)
  SC shellcheck      ERROR  shellcheck parse errors (SC1xxx); WARN for its warning/error rules. SC2086/SC2046 (unquoted
                            expansions) are only counted: paths here have no spaces, so they are noise unless asked for
                            (LINT_SC_ALL=1 prints them).
.mjs:
  M1 node-check      ERROR  node --check fails (syntax)
  M2 eslint          ERROR/WARN  eslint with qa/eslint.config.mjs (no-undef, unused vars, unreachable, dupe keys, ...)
"""
import ast, os, re, shutil, subprocess, tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
PYCMD = r'(?:(?:\S*/)?python[\d.]*|\$\{?\w*PY\w*(?::-[^}\s]*)?\}?)'   # python3, $PY, ${PY:-python3}, /tmp/bpyenv/bin/python
HD = re.compile(r"<<(-?)\s*(['\"]?)(\w+)\2")
REDIR = re.compile(r'^(?:\d*>>?&?\d*|\d*<|&>)')
DONE = re.compile(r'^\s*echo\s+["\']?[\w ]*(?:DONE|_OK|ALL OK)\b')
STEP = re.compile(r'^\s*(?:[A-Z_]+=\S+\s+)*(?:python3?|blender|\$\w*BL\w*|\$W/blender/blender|node|bash)\b')


def agole(src):
  return 'agole' in src.lower()


def split_segments(line):
  """Split one shell line into command segments on ; && || | & outside quotes."""
  segs, cur, q, i = [], '', None, 0
  while i < len(line):
    c = line[i]
    if q:
      cur += c
      if c == q: q = None
      elif c == '\\' and q == '"' and i + 1 < len(line): cur += line[i + 1]; i += 1
    elif c in '\'"': q = c; cur += c
    elif c == '#' and (not cur or cur[-1] in ' \t'): break
    elif c == '\\' and i + 1 < len(line): cur += c + line[i + 1]; i += 1
    elif c in ';|&':
      if c == '&' and (line[i + 1:i + 2] == '>' or cur.endswith('>') or cur.endswith('<')): cur += c
      else:
        segs.append(cur); cur = ''
        if line[i + 1:i + 2] == c: i += 1
    else: cur += c
    i += 1
  segs.append(cur)
  return [s.strip() for s in segs if s.strip()]


def words(seg):
  """Shell words, keeping quotes and $(...), ${...}, `...` inside one word."""
  out, cur, q, depth, i = [], '', None, 0, 0
  while i < len(seg):
    c = seg[i]
    if q:
      cur += c
      if c == q: q = None
    elif c in '\'"`': q = c; cur += c
    elif c == '$' and seg[i + 1:i + 2] in ('(', '{'): depth += 1; cur += c + seg[i + 1]; i += 1
    elif depth and c in '({': depth += 1; cur += c
    elif depth and c in ')}': depth -= 1; cur += c
    elif c.isspace() and not depth:
      if cur: out.append(cur); cur = ''
    else: cur += c
    i += 1
  if cur: out.append(cur)
  return out


def heredocs(lines):
  """[(start_line_idx, tag, body_start, body_end_exclusive, command_line)] for every heredoc."""
  out, i = [], 0
  while i < len(lines):
    l = lines[i]
    if l.strip().startswith('#'): i += 1; continue
    found = None
    for m in HD.finditer(l):
      if l[:m.start()][-1:] in ('"', "'"): continue
      found = m; break
    if not found: i += 1; continue
    dash, tag = found.group(1), found.group(3)
    j = i + 1
    while j < len(lines) and (lines[j].strip() if dash else lines[j]) != tag: j += 1
    out.append((i, tag, i + 1, j, l)); i = j + 1
  return out


def argv_use(tree):
  """(max index read, exact) where exact=False means argv is used in a way we can't count (slices, len, argparse)."""
  mx, exact = 0, True
  for n in ast.walk(tree):
    if isinstance(n, ast.Import) or isinstance(n, ast.ImportFrom):
      if any(a.name.split('.')[0] in ('argparse', 'getopt', 'optparse') for a in n.names) or getattr(n, 'module', '') in ('argparse',): exact = False
    if isinstance(n, ast.Attribute) and n.attr == 'argv' and isinstance(n.value, ast.Name) and n.value.id == 'sys':
      pass
  parents = {}
  for p in ast.walk(tree):
    for c in ast.iter_child_nodes(p): parents[c] = p
  for n in ast.walk(tree):
    if not (isinstance(n, ast.Attribute) and n.attr == 'argv' and isinstance(n.value, ast.Name) and n.value.id == 'sys'): continue
    p = parents.get(n)
    if isinstance(p, ast.Subscript) and p.value is n:
      s = p.slice
      if isinstance(s, ast.Constant) and isinstance(s.value, int) and s.value >= 0: mx = max(mx, s.value); continue
      if isinstance(s, ast.Slice) and s.step is None and isinstance(s.lower, ast.Constant) and isinstance(s.upper, ast.Constant):
        mx = max(mx, s.upper.value - 1)
        # 'a, b = sys.argv[1:3]' reads exactly those; other uses may tolerate fewer
        continue
      if isinstance(s, ast.Slice) and isinstance(s.lower, ast.Constant): mx = max(mx, s.lower.value - 1)
    exact = False
  return mx, exact


GLUED = re.compile(r'(\.[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*\s*\(.*\))\s*$')
SIDE = {'save', 'write', 'write_text', 'write_bytes', 'dump', 'savefig', 'export', 'apply', 'append', 'extend', 'update', 'close',
        'flush', 'to_mesh', 'transform_apply', 'link', 'unlink', 'remove', 'select_set', 'render', 'put', 'send', 'run', 'join', 'start'}


def glued_call(code, comment):
  """'x(...)   # prose ... word.save(path)': a method call glued onto the comment's last word that belongs to the code
  (space stars.py: the star images were never written). The code must be a bare expression whose value is dropped."""
  m = GLUED.search(comment)
  if not m: return None
  tail = m.group(1).strip()
  if tail[1:].split('(')[0].split('.')[0].strip() not in SIDE: return None
  code = code.strip()
  try:
    t0 = ast.parse(code); t1 = ast.parse(code + tail)
  except SyntaxError: return None
  if len(t0.body) == 1 and isinstance(t0.body[0], ast.Expr) and isinstance(t0.body[0].value, ast.Call) and len(t1.body) == 1:
    return tail
  return None


def comment_code(src):
  """Trailing comments that swallow code: '# note; x = 1' (lint_pipes E1) and '# prose word.save(p)' glued onto the
  comment's last word, as (line, tail)."""
  hits = []
  try: toks = list(tokenize.generate_tokens(iter(src.splitlines(True)).__next__))
  except Exception: return hits
  for t in toks:
    if t.type != tokenize.COMMENT or 'noqa' in t.string or 'lint:ok' in t.string: continue
    if not t.line[:t.start[1]].strip(): continue
    g = glued_call(t.line[:t.start[1]], t.string[1:])
    if g: hits.append((t.start[0], g)); continue
    if ';' not in t.string: continue
    tail = t.string[1:].split(';', 1)[1].strip()
    if not tail or tail[0] in ')]}': continue
    try: tree = ast.parse(tail)
    except SyntaxError: continue
    if tree.body and all(isinstance(s, (ast.Assign, ast.AugAssign, ast.Return, ast.If, ast.For, ast.With, ast.Delete, ast.Import, ast.ImportFrom)) or
                         (isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)) for s in tree.body):
      hits.append((t.start[0], tail))
  return hits


def env_names(seg):
  ws, names = words(seg), []
  for w in ws:
    m = re.match(r'^([A-Za-z_]\w*)=', w)
    if not m: break
    names.append(m.group(1))
  return names, ws[len(names):]


def py_target(ws):
  """For 'python3 x.py ...' return the script word, else None. (blender/wrappers may read the env themselves.)"""
  if ws and re.match(r'^(?:\S*/)?python3?$', ws[0]):
    for w in ws[1:]:
      if w.startswith('-'): continue
      return w if w.endswith('.py') else None
  return None


def find_script(word, path, root_hint):
  b = os.path.basename(word.strip('"\''))
  if '$' in b: return []
  base = os.path.dirname(os.path.abspath(path))
  # search up to tools/pipes (or the walked root) for a unique file with that name
  top = base
  while os.path.basename(top) not in ('pipes', '') and os.path.dirname(top) != top: top = os.path.dirname(top)
  if os.path.basename(top) != 'pipes': top = base
  hits = []
  for dp, dn, fn in os.walk(top):
    dn[:] = [d for d in dn if d not in ('.git', 'node_modules', '__pycache__', 'testdata', 'tex2k')]
    if b in fn: hits.append(os.path.join(dp, b))
  return hits


def imported(script):
  """The script plus every module it imports that sits beside it or in qa/ (one level deep)."""
  out, d = [script], os.path.dirname(script)
  try: tree = ast.parse(open(script, errors='replace').read())
  except SyntaxError: return out
  for n in ast.walk(tree):
    mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else []
    for m in mods:
      for base in (d, HERE):
        f = os.path.join(base, m.split('.')[0] + '.py')
        if os.path.isfile(f) and f not in out: out.append(f)
  return out


def reads_env(name, files):
  for f in files:
    try:
      if name in open(f, errors='replace').read(): return True
    except OSError: pass
  return False


def maybe_empty_vars(src):
  """Vars that can be empty: assigned straight from a positional ($1, ${2}) with no default."""
  v = set()
  for m in re.finditer(r'(?:^|[;\s])([A-Za-z_]\w*)=("?)\$\{?([1-9])\}?\2(?=[;\s]|$)', src, re.M): v.add(m.group(1))
  return v


def sh_file(path, src, ERR, WARN, root_hint=None):
  lines = src.splitlines()
  hds = heredocs(lines)
  in_body = set()
  for (i, tag, b0, b1, cmd) in hds: in_body.update(range(b0, b1 + 1))
  set_e = re.search(r'^\s*set\s+-\w*e|set -o errexit|^#!.*\s-\w*e\b|^\s*trap\s.+\sERR\b', src, re.M) is not None   # an ERR trap that counts failures and fails the run counts too
  set_u = re.search(r'^\s*set\s+-\w*u|set -o nounset', src, re.M) is not None
  # S1/S2/S3/E1 on python heredocs
  for (i, tag, b0, b1, cmd) in hds:
    pre = cmd[:HD.search(cmd).start()] if HD.search(cmd) else cmd
    m = None
    for m in re.finditer(r'((?:[A-Za-z_]\w*=\S+\s+)*)' + PYCMD + r'\s+-(?=\s|$)', pre): pass
    if not m: continue
    body = '\n'.join(lines[b0:b1]) + '\n'
    try: tree = ast.parse(body)
    except SyntaxError as e:
      ERR.append(f'{path}:{b0 + (e.lineno or 1)}: S1 heredoc Python does not compile: {e.msg}'); continue
    for ln, tail in comment_code(body):
      ERR.append(f'{path}:{b0 + ln}: E1 code after a comment will never run (heredoc): ...;{tail[:70]}')
    rest = pre[m.end():]
    rest = (split_segments(rest) or [''])[0]
    ws = [w for w in words(rest)]
    args, skip, variadic = [], False, False
    for w in ws:
      if skip: skip = False; continue
      if REDIR.match(w):
        if re.fullmatch(r'\d*>>?|\d*<|&>', w): skip = True
        continue
      if re.fullmatch(r'\$\{?\w+\}?', w) and not re.fullmatch(r'\$\{?[1-9]\}?', w): variadic = True   # unquoted $LIST may split
      if '@' in w or '*' in w: variadic = True
      args.append(w)
    mx, exact = argv_use(tree)
    if not variadic and mx > len(args):
      ERR.append(f'{path}:{i + 1}: S2 heredoc reads sys.argv[{mx}] but the command passes {len(args)} argument(s): IndexError')
    elif not variadic and exact and len(args) > mx:
      WARN.append(f'{path}:{i + 1}: S2 argument {len(args)} ({args[-1][:40]}) is passed to the heredoc but never read (sys.argv up to [{mx}])')
    for name in re.findall(r'([A-Za-z_]\w*)=', m.group(1) or ''):
      if name not in body:
        WARN.append(f'{path}:{i + 1}: S3 {name} is set for the heredoc but the heredoc never reads it')
  # line rules
  dangerous_empty = maybe_empty_vars(src)
  steps_unchecked = 0
  for i, l in enumerate(lines):
    if i in in_body: continue
    s = l.strip()
    if not s or s.startswith('#'): continue
    if re.search(r'\\[ \t]+$', l):
      ERR.append(f'{path}:{i + 1}: S4 "\\" followed by spaces does not continue the line: the next line runs as its own command')
    elif l.endswith('\\') and not l.endswith('\\\\'):
      nxt = lines[i + 1] if i + 1 < len(lines) else ''
      if not nxt.strip() or nxt.strip().startswith('#'):
        ERR.append(f'{path}:{i + 1}: S4 "\\" continues into a {"blank" if not nxt.strip() else "comment"} line: the command ends there and the arguments after it never reach it')
    for seg in split_segments(l):
      names, ws = env_names(seg)
      if names:
        tgt = py_target(ws)
        if tgt:
          files = find_script(tgt, path, root_hint)
          if len(files) == 1:
            reach = imported(files[0])
            for name in names:
              if not reads_env(name, reach):
                WARN.append(f'{path}:{i + 1}: S3 {name} is set for {os.path.basename(files[0])} but neither it nor what it imports reads {name}')
      if '-P' in ws and ('blender' in ' '.join(ws[:1]) or re.search(r'blender|\$BL|\$\{?BL', ws[0] if ws else '')):
        k = ws.index('-P')
        tail = [w for w in ws[k + 2:] if not REDIR.match(w)]
        # drop redirection targets
        clean, skip = [], False
        for w in ws[k + 2:]:
          if skip: skip = False; continue
          if REDIR.match(w):
            if re.fullmatch(r'\d*>>?|\d*<|&>', w): skip = True
            continue
          clean.append(w)
        if clean and clean[0] != '--' and not clean[0].startswith('-'):
          WARN.append(f'{path}:{i + 1}: S5 arguments after -P {os.path.basename(ws[k + 1])} have no "--" before them: Blender takes them, the script never sees them')
      if ws and ws[0] == 'rm' and any(re.fullmatch(r'-\w*r\w*', w) or w == '-rf' for w in ws[1:]):
        for w in ws[1:]:
          mm = re.fullmatch(r'"?\$\{?([A-Za-z_]\w*|[1-9])\}?"?(/|/\*|/\*\.\w+)?"?', w)
          if not mm: continue
          v = mm.group(1)
          if (v.isdigit() or v in dangerous_empty) and not set_u and ('${%s:?' % v) not in src and not re.search(r'\[\s+-[nz]\s+"?\$\{?%s\b' % re.escape(v), src):
            ERR.append(f'{path}:{i + 1}: S6 rm -rf {w}: {v} can be empty (set from a positional, no set -u or ${{{v}:?}}), so this deletes {"/" + (mm.group(2) or "")[1:] if mm.group(2) else "the current directory target"}')
    # S7 bookkeeping: an unguarded heavy step at top level
    if not set_e and STEP.match(l) and '||' not in l and '&&' not in l and not l.startswith((' ', '\t')): steps_unchecked += 1
    if not set_e and DONE.match(l) and not l.startswith((' ', '\t')) and steps_unchecked and i >= len(lines) - 3:
      WARN.append(f'{path}:{i + 1}: S7 prints "{s[5:40]}" with no set -e after {steps_unchecked} unchecked step(s): the marker prints and the pod logs rc=0 even if they failed (add || or set -e where a step must succeed)')


SC_COUNT = {'SC2086', 'SC2046'}


def shellcheck(paths, ERR, WARN, NOTE):
  sc = shutil.which('shellcheck')
  if not sc: NOTE.append('shellcheck not on PATH: SC rules skipped (apt-get install shellcheck or pip install shellcheck-py)'); return
  if not paths: return
  r = subprocess.run([sc, '-f', 'gcc', '-s', 'bash'] + paths, capture_output=True, text=True)
  counted = {}
  for ln in r.stdout.splitlines():
    m = re.match(r'^(.*?):(\d+):(\d+): (\w+): (.*) \[(SC\d+)\]$', ln)
    if not m: continue
    f, line, col, sev, msg, code = m.groups()
    if code in SC_COUNT and not os.environ.get('LINT_SC_ALL'): counted[code] = counted.get(code, 0) + 1; continue
    if code.startswith('SC1') and sev == 'error': ERR.append(f'{f}:{line}: SC {code} {msg}')
    elif sev in ('error', 'warning'): WARN.append(f'{f}:{line}: SC {code} {msg}')
    elif os.environ.get('LINT_SC_ALL'): WARN.append(f'{f}:{line}: SC {code} ({sev}) {msg}')
  if counted: NOTE.append('shellcheck unquoted expansions (not shown, LINT_SC_ALL=1 lists them): ' + ', '.join(f'{k} x{v}' for k, v in sorted(counted.items())))


def mjs(paths, ERR, WARN, NOTE):
  node = shutil.which('node')
  if not node: NOTE.append('node not on PATH: M1 skipped')
  else:
    for p in paths:
      r = subprocess.run([node, '--check', p], capture_output=True, text=True)
      if r.returncode:
        msg = [x for x in r.stderr.splitlines() if 'Error' in x][:1]
        loc = re.search(r':(\d+)\s*$', r.stderr.splitlines()[0]) if r.stderr else None
        ERR.append(f'{p}:{loc.group(1) if loc else 1}: M1 node --check fails: {(msg or ["syntax error"])[0][:100]}')
  es = shutil.which('eslint')
  if not es: NOTE.append('eslint not on PATH: M2 skipped (npm i -g eslint)'); return
  if not paths: return
  cfg = os.path.join(HERE, 'eslint.config.mjs')
  absp = {os.path.abspath(p): p for p in paths}
  r = subprocess.run([es, '--no-config-lookup', '-c', cfg, '-f', 'json'] + list(absp), capture_output=True, text=True, cwd='/')
  try:
    import json
    for f in json.loads(r.stdout or '[]'):
      for m in f.get('messages', []):
        rel = absp.get(f['filePath'], f['filePath'])
        if m.get('ruleId') is None and not m.get('fatal'): NOTE.append(f'eslint: {rel}: {m.get("message", "")[:100]}'); continue
        if m.get('fatal'): continue   # a parse error: M1 already reports it
        (ERR if m.get('severity') == 2 else WARN).append(f'{rel}:{m.get("line", 1)}: M2 {m["ruleId"]} {m.get("message", "")[:100]}')
  except ValueError:
    NOTE.append('eslint gave no JSON: ' + (r.stderr or r.stdout)[:120].replace('\n', ' '))


def run(files, ERR, WARN, NOTE):
  sh, mj, skipped = [], [], []
  for f in files:
    if not (f.endswith('.sh') or f.endswith('.mjs')): continue
    src = open(f, errors='replace').read()
    if agole(src): skipped.append(f); continue
    (sh if f.endswith('.sh') else mj).append(f)
  bash = shutil.which('bash')
  for f in sh:
    sh_file(f, open(f, errors='replace').read(), ERR, WARN)
    if bash:
      r = subprocess.run([bash, '-n', f], capture_output=True, text=True)
      if r.returncode:
        first = (r.stderr.strip().splitlines() or ['syntax error'])[0]
        ln = re.search(r'line (\d+)', first)
        ERR.append(f'{f}:{ln.group(1) if ln else 1}: S0 bash -n: {first.split(": ", 2)[-1][:110]}')
  shellcheck(sh, ERR, WARN, NOTE)
  mjs(mj, ERR, WARN, NOTE)
  if skipped: NOTE.append(f'skipped {len(skipped)} script(s) that use agole: ' + ', '.join(os.path.basename(s) for s in skipped))
  return len(sh), len(mj)
