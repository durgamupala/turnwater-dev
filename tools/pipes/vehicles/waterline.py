"""Boot-topping vs the measured waterline (13 Dec, tug vehicles83: 0.6 m of red bottom paint above the water and the
propeller breaking the surface, because boot_z was set by eye and the ship was too light).

A ship's boot-topping is the band between her light and load waterlines, so the line where the bottom colour stops
(fit.boot_z, m above the keel) must sit at or above the light waterline and no more than BAND m above the load
waterline. Below the light line the topside paint runs under water; far above the load line she shows a wide stripe of
antifouling red that no real ship in service shows."""
BAND = 0.35


def boot_issues(boot_z, draft_empty, draft_loaded, band=BAND):
  if boot_z is None or draft_empty is None: return []
  top = (draft_loaded if draft_loaded is not None else draft_empty) + band
  if boot_z < draft_empty - 0.02: return ['bottom paint stops at %.2f m, under the light waterline %.2f m: topside paint runs under water' % (boot_z, draft_empty)]
  if boot_z > top: return ['bottom paint up to %.2f m but she floats at %.2f-%.2f m: %.2f m of antifouling shows above the water' % (boot_z, draft_empty, draft_loaded or draft_empty, boot_z - draft_empty)]
  return []
