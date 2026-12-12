# Veyra's clouds from Earth's NASA cloud mosaic, moved so they don't trace Earth's own weather but keep its physics.
# A storm turns counter-clockwise (seen from space) in the north and clockwise in the south (Coriolis). A map flipped
# east-west reverses every storm's turn (v5 did this); flipping north-south moves each storm to the other hemisphere
# AND reverses its turn, so every storm still turns the right way for where it now is. Then a turn in longitude.
import numpy as np
SHIFT_DEG = 137
def cloud_xform(cl):
  """cl: equirect cloud cover (H, W), north up, east right -> Veyra's."""
  return np.roll(cl[::-1, :], int(cl.shape[1] * SHIFT_DEG / 360), 1)
def point_map(lat, lon, xform=cloud_xform, H=180, W=360):
  """where (lat, lon) lands under xform, found by marking one pixel (so any xform can be checked)."""
  a = np.zeros((H, W), np.float32); i = int((90 - lat) / 180 * H); j = int((lon + 180) / 360 * W) % W; a[i, j] = 1
  i2, j2 = np.unravel_index(np.argmax(xform(a)), a.shape); return 90 - (i2 + 0.5) * 180 / H, (j2 + 0.5) * 360 / W - 180
def turn_ok(xform=cloud_xform):
  """a small loop of points round a northern storm (counter-clockwise) must come out turning counter-clockwise if it
  stays north, clockwise if it lands south; and the same test from the south."""
  res = []
  for lat0 in (40.0, -40.0):
    loop = [(lat0, 0.0), (lat0, 8.0), (lat0 + 6, 8.0), (lat0 + 6, 0.0)]          # east then north: counter-clockwise
    m = [point_map(a, b, xform) for a, b in loop]
    area = sum((m[k][1] * m[(k + 1) % 4][0] - m[(k + 1) % 4][1] * m[k][0]) for k in range(4))   # >0 counter-clockwise (lon=x, lat=y)
    # the same CCW loop is tested in both hemispheres: whatever storm it traces, its turn must flip exactly when the
    # move puts it in the other hemisphere, and stay when it stays
    want_ccw = (lat0 > 0) == (m[0][0] > 0)
    res.append((area > 0) == want_ccw)
  return all(res)
