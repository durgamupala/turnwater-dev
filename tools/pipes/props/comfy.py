# Tiny client for a local ComfyUI server (http://127.0.0.1:8188): queue a prompt, wait, return its history entry.
import json, time, urllib.request, urllib.error

URL = 'http://127.0.0.1:8188'


def get(path):
  with urllib.request.urlopen(URL + path, timeout=60) as r: return json.loads(r.read())


def wait_up(secs=900):
  t = time.time()
  while time.time() - t < secs:
    try: get('/system_stats'); return True
    except Exception: time.sleep(3)
  raise RuntimeError('ComfyUI did not start')


def run(prompt, timeout=1800):
  body = json.dumps({'prompt': prompt}).encode()
  req = urllib.request.Request(URL + '/prompt', body, {'Content-Type': 'application/json'})
  try:
    with urllib.request.urlopen(req, timeout=60) as r: pid = json.loads(r.read())['prompt_id']
  except urllib.error.HTTPError as e:
    raise RuntimeError('prompt rejected: ' + e.read().decode()[:4000])
  t = time.time()
  while time.time() - t < timeout:
    h = get('/history/' + pid)
    if pid in h:
      st = h[pid].get('status', {})
      if st.get('status_str') == 'error':
        msgs = [m for m in st.get('messages', []) if m[0] == 'execution_error']
        raise RuntimeError('execution error: ' + json.dumps(msgs)[:4000])
      if st.get('completed') or h[pid].get('outputs'): return h[pid]
    time.sleep(2)
  raise RuntimeError('timeout')
