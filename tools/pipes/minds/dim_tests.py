# Controls for dimensions.py: run its formulas with Earth's constants and compare with values measured on Earth,
# then check that changing one constant moves each number the way its physics law says. If a control fails, every
# dimension's numbers are suspect.
#   python3 dim_tests.py      (exit 1 on any failure)
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import dimensions as DM
HOME = json.load(open(os.path.join(HERE, 'dimensions.json')))['home']
EARTH = dict(HOME, g=9.81)
bad = 0
def check(name, ok, got):
  global bad; bad += not ok; print('%-4s %-62s %s' % ('ok' if ok else 'BAD', name, got))
e = DM.derive(dict(EARTH, id='earth'), EARTH)
# Earth controls (measured values)
check('walk speed near people\'s preferred 1.2-1.6 m/s', 1.2 <= e['walk_m_s'] <= 1.6, e['walk_m_s'])
check('standing jump of an untrained adult 0.25-0.5 m', 0.25 <= e['jump_m'] <= 0.5, e['jump_m'])
check('10 m drop takes 1.43 s (sqrt(2h/g))', abs(e['fall_10m_s'] - 1.43) <= 0.01, e['fall_10m_s'])
check('deep-water 10 m wave runs 3.95 m/s (Airy)', abs(e['wave_10m_speed_m_s'] - 3.95) <= 0.02, e['wave_10m_speed_m_s'])
check('rain falls at ~9 m/s (Gunn & Kinzer 1949, 2-5 mm drops)', 8 <= e['rain_speed_m_s'] <= 10, e['rain_speed_m_s'])
def near(a, b, t=0.015): return all(abs(x - y) <= t for x, y in zip(a, b))
# blackbody colours as linear sRGB, max channel 1, from colour-science 0.4 (sd_blackbody, CIE 1931 2 deg, 380-780 nm
# in 5 nm steps, XYZ_to_sRGB without encoding): an independent implementation of the same physics
REF = {5800: [1.0, 0.879, 0.827], 3000: [1.0, 0.477, 0.154], 6504: [1.0, 0.943, 0.993]}
for T in (5800, 6504):
  got = DM.derive(dict(EARTH, sun_K=T, id='s%d' % T), EARTH)['sun_rgb']
  check('%d K blackbody matches colour-science within 0.015' % T, near(got, REF[T]), (got, REF[T]))
r, g_, b = e['sky_rgb']; check('clear sky is blue: b > g > r', b > g_ > r, e['sky_rgb'])
r, g_, b = e['sunset_sun_rgb']; check('setting sun is red-orange: r > g > b', r > g_ > b, e['sunset_sun_rgb'])
check('pure-air visual range 300-370 km (Koschmieder, Rayleigh only)', 300 <= e['see_far_km'] <= 370, e['see_far_km'])
check('3 space dimensions: fields fall off as 1/r^2', e['field_falloff'] == '1/r^2' and e['lamp_reach_vs_home'] == 1.0, e['field_falloff'])
check('running at 5 m/s shifts colour by < 1e-7', abs(e['running_colour_shift'] - 1) < 1e-7, e['running_colour_shift'])
# scaling laws: change one constant, the numbers move as their law says
g2 = DM.derive(dict(EARTH, g=2 * 9.81, id='g2'), EARTH)
check('double g: walk speed x sqrt(2)', abs(g2['walk_m_s'] / e['walk_m_s'] - math.sqrt(2)) < 0.02, g2['walk_m_s'])
check('double g: jump height halves', abs(g2['jump_m'] / e['jump_m'] - 0.5) < 0.05, g2['jump_m'])
check('double g: tallest pole x 2^(-1/3)', abs(g2['tallest_oak_pole_m'] / e['tallest_oak_pole_m'] - 2 ** (-1 / 3)) < 0.01, g2['tallest_oak_pole_m'])
thin = DM.derive(dict(EARTH, air_bar=0.25, id='thin'), EARTH)
check('quarter the air: four times farther seen', abs(thin['see_far_km'] / e['see_far_km'] - 4) < 0.02, thin['see_far_km'])
check('quarter the air: less haze', thin['haze'] < e['haze'], thin['haze'])
cool = DM.derive(dict(EARTH, sun_K=3000, id='cool'), EARTH)
check('3000 K blackbody matches colour-science within 0.015', near(cool['sun_rgb'], REF[3000]), (cool['sun_rgb'], REF[3000]))
four = DM.derive(dict(EARTH, space_dims=4, id='four'), EARTH)
check('4 space dimensions: 1/r^3, a lamp reaches less far', four['field_falloff'] == '1/r^3' and four['lamp_reach_vs_home'] < 1, four['lamp_reach_vs_home'])
back = DM.derive(dict(EARTH, arrow=-1, id='back'), EARTH)
check('arrow of time backward: the reverse-effects rule is written', any('backward' in x for x in back['rules']), back['arrow'])
slow = DM.derive(dict(EARTH, c_m_s=20.0, id='slowlight'), EARTH)
check('light at 20 m/s: running at 5 m/s shifts colour by sqrt(5/3)', abs(slow['running_colour_shift'] - math.sqrt(1.25 / 0.75)) < 1e-3, slow['running_colour_shift'])
print('DIM_TESTS', 'PASS' if not bad else 'FAIL', bad, 'bad')
sys.exit(1 if bad else 0)
