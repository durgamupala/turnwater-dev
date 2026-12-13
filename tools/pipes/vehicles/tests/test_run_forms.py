"""every vehicle form in forms.py's dispatch must be routed to fit_vehicle (and KEEP_POSE) in invent/run.sh and fit_vehicle.py.
A missing name made the pod fit the steam tug with fit_body.py (KeyError solid_share, verdict FIX on 'no fit')."""
import os, re, unittest
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, '..', '..')
def forms():
  s = open(os.path.join(P, 'vehicles', 'forms.py')).read(); d = s[s.rindex("{'travois'"):]
  return set(re.findall(r"'(\w+)':", d.split('}[F')[0])) - {'assembly'}
class RunForms(unittest.TestCase):
  def test_run_sh(self):
    rs = open(os.path.join(P, 'invent', 'run.sh')).read().splitlines()
    for key in ('POSE=', 'FIT=$(dirname'):
      line = next(l for l in rs if key in l); got = set(re.search(r'"form": "\(([^)]*)\)"', line).group(1).split('|'))
      self.assertFalse(forms() - got, 'run.sh %s line misses %s' % (key, sorted(forms() - got)))
  def test_fit_vehicle(self):
    s = open(os.path.join(P, 'vehicles', 'fit_vehicle.py')).read()
    miss = [f for f in forms() if "'%s'" % f not in s and '"%s"' % f not in s]
    self.assertFalse(miss, 'fit_vehicle.py never names %s' % miss)
if __name__ == '__main__': unittest.main()
