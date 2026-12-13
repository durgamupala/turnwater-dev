import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from waterline import boot_issues


class Boot(unittest.TestCase):
  def test_in_band(self):
    self.assertEqual(boot_issues(3.0, 2.77, 3.16), [])        # tug after the fix
    self.assertEqual(boot_issues(5.6, 1.67, 5.56), [])        # cargo ship in ballast: wide band is real

  def test_cruise_shows_red(self):
    self.assertTrue(boot_issues(3.4, 2.22, 2.83)[0].startswith('bottom paint up to'))

  def test_under_light_line(self):
    self.assertTrue(boot_issues(0.42, 0.68, 0.73)[0].startswith('bottom paint stops'))

  def test_no_boot(self):
    self.assertEqual(boot_issues(None, 1.0, 1.2), [])


if __name__ == '__main__': unittest.main()
