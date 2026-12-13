# 13 Dec (p65): pods booted before the jump-first boot.sh give the 'jump' lane one turn per pass (~13 jobs, ~4 h).
# This daemon keeps .rr-last pointing at the key just BEFORE 'jump' in .rr-last.order while this pod still has
# undone jump lines, so the next job is a jump line; once they're all done, it leaves the round robin alone.
import os, time
W = '/workspace'; pod = os.environ.get('POD', '')
while True:
  try:
    done = set(open(W + '/.jobs-done').read().split())
    pend = [l.split(':', 1)[0] for l in open(W + '/queue.all').read().split('\n') if l.startswith('jump.') and ': ' in l]
    pend = [n for n in pend if n not in done and ('@' not in n or not pod or n.rsplit('@', 1)[1] == pod)]
    order = open(W + '/.rr-last.order').read().split()
    if pend and 'jump' in order:
      prev = order[order.index('jump') - 1]
      cur = open(W + '/.rr-last').read().strip() if os.path.exists(W + '/.rr-last') else ''
      if cur != prev: open(W + '/.rr-last', 'w').write(prev + '\n')
  except Exception: pass
  time.sleep(1)
