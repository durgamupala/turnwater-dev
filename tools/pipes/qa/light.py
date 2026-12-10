# Shared physical lighting for every check render (and the numbers the game must copy):
# world = the captured sky with the sun cut out (env_<t>.hdr, strength 1), sun lamp = the sun's own irradiance
# measured from the same capture, exposure = what brings a white-balanced 18% grey card on flat ground to mid grey.
import math
def setup(bpy, sc, sky, sun_obj, yaw_rad=0.0, dark_boost=0.0):
  rgb = sky.get('sun_irradiance_rgb', [0, 0, 0]); E = sum(rgb) / 3
  el = math.radians(max(0.0, sky['sun_elevation_deg'])); skyE = sum(sky.get('sky_irradiance_rgb', [1, 1, 1])) / 3
  if E > 0:
    sun_obj.data.energy = E; sun_obj.data.color = [c / max(rgb) for c in rgb]
  else:
    sun_obj.data.energy = 0.0
  tot = E * math.sin(el) + skyE
  sc.view_settings.exposure = math.log2(math.pi / max(tot, 1e-4)) + dark_boost
  return {'sun_strength': round(E, 3), 'sky_irradiance': round(skyE, 3), 'exposure': round(sc.view_settings.exposure, 3)}
