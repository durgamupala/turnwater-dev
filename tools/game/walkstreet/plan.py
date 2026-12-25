"""What stands where in the walkable street, after game/src/foot/town.ts of the walking page: x = w (across, + = the far side), z = s (along). One list for houses, ground, walls and light."""
HALF = 6.7; END = 76.; PAVE = .12
CUT = ((27., 31.2), (60.4, 64.4)); BACK = (18.4, 22.4); B0, B1 = -5., 66.
BAKERY = (9.3, 16.3, 6.7, 16.7)          # z from, to; x from, to: a piece of its own, made elsewhere, gone on day 5
HOME = (8., 20., -7.4, -17.); PATH = (20.2, 22.6)
PLOT = (23., 35.5)                       # houses 7 and 8 of the back lane: two shut houses on day 1, grass from day 2
GAP = (18., 22.8); YARD = -.6            # the piece of the lane's end wall that a shell can bring down, and how far its floor reaches into the lane; behind it a passage runs back to the street
SHOP = (1., 11.)                         # the brothers' workshop on the back lane, can be entered: made elsewhere, a plain front until then
# far row, near row, back lane: side (+1 = the front looks toward -x), front x, z from, length, floors, floor height, wall, roof, shop, dormers, paint
def rows():
    F = []
    def row(name, face, x, z0, z1, spec, deep):
        n = sum(s[0] for s in spec); z = z0
        for i, (k, *r) in enumerate(spec): L = (z1 - z0) * k / n; F.append(dict(row=name, s=face, x=x + (.0, .16, .05, .22)[i % 4], z=z, L=L + .004, deep=deep, floors=r[0], fh=r[1], wall=r[2], roof=r[3], shop=r[4], dorm=r[5], k=r[6])); z += L
    row('far', 1, HALF, -7, 9.3, [(8, 3, 3.1, 'wall5', 'roof2', False, 1, 0), (8.3, 2, 3.2, 'wall1', 'roof1', True, 2, 1)], 8.6)
    row('far', 1, HALF, 16.3, 27, [(10.7, 3, 3.05, 'wall0', 'roof0', True, 2, 2)], 8.6)
    row('far', 1, HALF, 31.2, 60.4, [(7.4, 3, 3.15, 'wall3', 'roof3', False, 1, 3), (7., 2, 3.2, 'wall5', 'roof0', True, 2, 0), (7.6, 3, 3.05, 'wall2', 'roof1', False, 2, 1), (7.2, 2, 3.3, 'wall4', 'roof2', True, 1, 2)], 8.6)
    row('far', 1, HALF, 64.4, 73.6, [(9.2, 3, 3.1, 'wall1', 'roof0', False, 2, 3)], 8.6)
    row('near', -1, -HALF, -7, 7.8, [(7., 3, 3.2, 'wall1', 'roof1', False, 1, 2), (7.8, 2, 3.2, 'wall4', 'roof3', True, 2, 1)], 8.6)
    row('near', -1, -HALF, 22.6, 73.6, [(8.6, 3, 3.1, 'wall4', 'roof2', True, 2, 0), (7.6, 2, 3.25, 'wall0', 'roof0', False, 1, 3), (9.2, 3, 3.05, 'wall3', 'roof1', True, 2, 1), (8.2, 3, 3.15, 'wall2', 'roof3', False, 0, 2), (8.8, 2, 3.3, 'wall5', 'roof0', True, 2, 0), (8.6, 3, 3.1, 'wall1', 'roof2', True, 1, 3)], 8.6)
    row('back', 1, BACK[1] + .3, 11, 23, [(12, 2, 3., 'wall2', 'roof1', False, 2, 1)], 7.6)
    row('back', 1, BACK[1] + .3, 35.5, 66, [(10, 2, 3.05, 'wall4', 'roof0', False, 1, 0), (10.3, 2, 3., 'wall0', 'roof2', False, 2, 3), (10.2, 2, 3.1, 'wall5', 'roof1', False, 1, 2)], 7.6)
    row('shop', 1, BACK[1] + .3, *SHOP, [(10, 2, 3.1, 'wall5', 'roof3', False, 0, 1)], 7.6)
    row('shut', 1, BACK[1] + .3, *PLOT, [(6.2, 2, 3., 'wall1', 'roof2', False, 1, 2), (6.3, 2, 3., 'wall3', 'roof0', False, 1, 0)], 7.6)
    return F
