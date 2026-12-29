"""Recordings of real women -> game/public/foot/woman.bin, the same kind of file as motion.bin (game/src/foot/motion.ts reads both).
   python3 build_woman.py ACCAD_DIR CMU_DIR STYLE_DIR OUT.bin
ACCAD_DIR: Female1_*.bvh of accad.osu.edu/research/motion-lab/system-data (Open Motion Project by ACCAD/The Ohio State University, CC BY 3.0: name them).
CMU_DIR: 111, 113, 114 (one woman, before and after her child was born) of huggingface.co/datasets/kakakim/CMU-Mocap-SOMA. STYLE_DIR holds FW.npz, for the rest pose.
`go`, `turn`, `idle`, `side`, `back` are for walking freely; `take` clips are played as they are (take.ts)."""
import sys, json, struct, glob, os, numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as R
import soma, bvh
ACC, CMU, STY, OUT = sys.argv[1:5]; FPS = 30; soma.rest(f'{STY}/FW.npz'); HIP = np.array([0.13, -0.093, 0.025]); ANKLE = 0.082
def code(f):
    """Female1_A01_Stand.bvh -> A01_Stand; Male2_A1_Stand.bvh -> M2_A01_Stand"""
    who, c, *rest = os.path.basename(f)[:-4].split('_'); c = c[0] + c[1:].zfill(2) if who != 'Female1' and c[1:].isdigit() else c; return '_'.join(([] if who == 'Female1' else ['M' + who[-1]]) + [c, *rest])
A = {code(f): f for f in sorted(glob.glob(f'{ACC}/**/*.bvh', recursive=True))}; MEN = {}
FREE = [(k, 'go') for k in A if k[0] == 'B' and k[1] != '_' and not any(w in k for w in ('Box', 'Crouch', 'Hop', 'Leap', 'Skip', 'SideStep', 'Backward', 'WalkBack'))] + [(k, 'go') for k in ('C02_RunToStand', 'C03_Run', 'C04_RunToWalk1', 'C05_WalkToRun', 'C11_RunTurnLeft90', 'C12_RunTurnLeft45', 'C13_RunTurnLeft135', 'C14_RunTurnRight90', 'C15_RunTurnRight45', 'C16_RunTurnRight135', 'C18_RunChangeDirection')]
FREE += [('A01_Stand', 'idle'), ('A02_Sway', 'idle'), ('A02_SwayT2', 'idle'), ('A04_Look', 'idle'), ('B22_SideStepLeft', 'side'), ('B23_SideStepRight', 'side'), ('B05_WalkBackwards', 'back')]
# name in the game: (file, first second, last second)
TAKES = {'sway': ('A02_Sway', 0, 99), 'look': ('A04_Look', 0, 99), 'wait': ('D2_Wait', 0, 99), 'talk': ('D3_ConversationGestures', 0, 25), 'turn': ('B15_WalkTurnAround180', 0, 99), 'walk': ('B03_Walk1', 0, 99), 'start': ('B01_StandToWalk', 0, 99), 'run': ('C05_WalkToRun', 0, 99), 'runstop': ('C02_RunToStand', 0, 99),
  'pickup': ('A05_PickUpBox', 0, 99), 'lift': ('A06_LiftBox', 0, 99), 'walkpick': ('B19_WalkToPickUpBox', 0, 99), 'walkbox': ('B20_WalkWithBox', 0, 99), 'putbox': ('B21_PutDownBoxToWalk', 0, 99), 'crouch': ('A07_Crouch', 0, 99), 'runcrouch': ('C26_RunToCrouch', 0, 99), 'crouchrun': ('C27_CrouchToRun1', 0, 99), 'stop': ('B02_WalkToStand', 0, 99), 'walkcrouch': ('B24_WalkToCrouch', 0, 99), 'crouchwalk': ('B25_CrouchToWalk', 0, 99), 'liedown': ('A08_CrouchToLie', 0, 99), 'getup': ('A10_LieToCrouch', 0, 99), 'crawl': ('A11_CrawlForward', 0, 10), 'leap': ('B18_WalkToLeapToWalk', 0, 99), 'skip': ('A13_Skipping', 0, 99), 'cartwheel': ('D6_CartWheel', 0, 99),
  'sit': ('113_15', 0, 99), 'floor': ('113_08', 0, 99), 'yawn': ('113_23', 0, 99), 'stairs': ('113_19', 0, 99), 'stepover': ('113_22', 0, 99), 'run113': ('113_07', 0, 99), 'walk113': ('113_25', 0, 99), 'bow': ('113_02', 0, 99), 'step': ('111_31', 0, 99), 'wave': ('113_27', 0, 99), 'stretch': ('114_16', 0, 99)}
# other people and other takes: a list {name: [file, first second, last second]} as fifth argument; nothing for walking freely then
if len(sys.argv) > 5: L = json.load(open(sys.argv[5])); FREE = [tuple(x) for x in L.pop('_free', [])]; TAKES = {k: tuple(v) for k, v in L.items()}
SUBJECTS = sorted({f.split('_')[0] for f, _, _ in TAKES.values() if f[:1].isdigit()})
def soft(x, s):
    n = min(len(x) - 1, int(s * 4)); a = 2 * x[0] - x[1:n + 1][::-1]; b = 2 * x[-1] - x[-n - 1:-1][::-1]
    return gaussian_filter1d(np.concatenate([a, x, b]), s, axis=0)[n:n + len(x)]
# her collar bones start higher in the measured body than in a real one, so they hung 40 degrees down: how she stands is where they lie, a little below level
# what she stepped on besides the floor, metres above it
LEVELS = {'stairs': (0, .143, .284), 'step': (0, .287)}
def stand():
    m = bvh.load(A['A01_Stand']); i = m['names'].index; G = m['G'][:, [i(k) for k in bvh.KEEP]]; return {j: R.from_matrix(np.einsum('nji,njk->nik', G[:, 3], G[:, j])).mean().as_matrix() for j in (6, 10)}
REST = stand()
HEAD = {}
def man(who):
    """the two men were measured with other axes in hips, back, neck, head and collar bones: what turns theirs into hers, from how each of them stands"""
    if who in MEN: return MEN[who]
    def still(f):
        m = bvh.load(f); i = m['names'].index; X = m['X']; d = X[:, i('LeftUpLeg')] - X[:, i('RightUpLeg')]; d[:, 1] = 0; d = d.mean(0); d /= np.linalg.norm(d); F = np.stack([d, [0, 1, 0], np.cross(d, [0, 1, 0])], 1); return F.T @ np.stack([R.from_matrix(m['G'][:, i(k)]).mean().as_matrix() for k in bvh.KEEP])
    a, b = still(A[who + '_A01_Stand']), still(A['A01_Stand']); MEN[who] = {j: a[j].T @ b[j] for j in (0, 1, 2, 3, 4, 5, 6, 10)}
    # their right arm is counted the other way round, and their thighs and shins do not lie along their own axes (5 degrees more: standing still their knees would stay bent 12)
    for j in (11, 12, 13): MEN[who][j] = np.diag([-1.0, 1, -1])
    m = bvh.load(A[who + '_A01_Stand'])
    for j, k in ((14, 'LeftLeg'), (15, 'LeftFoot'), (18, 'RightLeg'), (19, 'RightFoot')): d = -m['off'][m['names'].index(k)]; d = d / np.linalg.norm(d); ax = np.cross([0, 1, 0], d); MEN[who][j] = R.from_rotvec(ax / np.linalg.norm(ax) * np.arccos(d[1])).as_matrix() @ R.from_euler('x', 2.5 if j in (14, 18) else -2.5, degrees=True).as_matrix()
    return MEN[who]
def person(f):
    """turns of the 22 joints, middle between the hip joints, ankles, balls, toes, leg length, 30 a second"""
    if f in A:
        m = bvh.load(A[f]); i = m['names'].index; g = [i(k) for k in bvh.KEEP]; G, X, leg = m['G'][:, g], m['X'], abs(m['off'][i('LeftLeg')][1] + m['off'][i('LeftFoot')][1]); a, b, c, e = ('UpLeg', 'Foot', 'ToeBase', 'ToeBase_end'); st = 1
        # in all 81 files her trunk leans 3 to 4 degrees back even when she stands still: the way the suit was measured, not the way she stands
        X, G = X.copy(), G.copy()
        if f[0] == 'M':
            leg = np.linalg.norm(m['off'][i('LeftLeg')]) + np.linalg.norm(m['off'][i('LeftFoot')])
            for j, C in man(f[:2]).items(): G[:, j] = G[:, j] @ C
        side = G[:, 0, :, 0]; Q0 = R.from_rotvec(side * np.radians(3.5)).as_matrix(); G = G.copy()
        for j in (1, 2, 3, 6, 10): G[:, j] = Q0 @ G[:, j]
        for j, sg in ((6, -1), (10, 1)): G[:, j] = np.einsum('nij,njk,kl->nil', G[:, 3], np.einsum('nji,njk->nik', G[:, 3], G[:, j]), REST[j].T @ R.from_euler('z', sg * 7, degrees=True).as_matrix())
    else:
        m = soma.load(f'{CMU}/{f}.npz'); s = 0.97 if f[:3] in ('111', '113', '114') else 1.0; X = soma.places(m, s); i = soma.idx; G = m['G'][:, [i(k) for k in soma.KEEP]]; at = soma.REST['at']; leg = s * (at[i('LeftLeg')][1] - at[i('LeftFoot')][1]); a, b, c, e = ('Leg', 'Foot', 'ToeBase', 'ToeBase'); st = int(round(m['fps'] / FPS))
        # the markers on this woman's head sat askew, by the same turn in every one of her files: turned back once for all
        who = f.split('_')[0]
        if who in HEAD: G = G.copy(); G[:, 5] = G[:, 5] @ HEAD[who]
    p = lambda k: np.stack([X[:, i(s + k)] for s in ('Left', 'Right')], 1)[::st]
    q = lambda k: X[:, [i('Left' + k), i('Right' + k)]][::st]
    return G[::st], p(a).mean(1), p(b), p(c), q('Hand'), leg
def askew(files):
    """the turn between a head that looks ahead (5 degrees down) over the chest and the head as it was measured, while she stands and walks"""
    out = []
    for f in files:
        G = person(f)[0]; fw = G[:, 0, :, 2] + G[:, 3, :, 2]; ok = (G[:, 0, 1, 1] > 0.96) & (G[:, 3, 1, 1] > 0.94); yaw = np.arctan2(fw[ok, 0], fw[ok, 2])
        if ok.sum(): out.append(np.einsum('nji,njk->nik', G[ok, 5], (R.from_rotvec(np.stack([0 * yaw, yaw, 0 * yaw], 1)) * R.from_euler('x', 5, degrees=True)).as_matrix())[::3])
    if not out: return np.eye(3)
    q = R.from_matrix(np.concatenate(out)); m = q.mean()
    for _ in range(12): w = 1 / (0.1 + (m.inv() * q).magnitude()); m = q.mean(w)
    print('head askew', files[0][:3], np.degrees(m.as_rotvec()).round(1), 'left', np.degrees(np.median((m.inv() * q).magnitude())).round(1)); return m.as_matrix()
if os.path.exists(CMU): HEAD.update({k: askew([f for _, (f, a, b) in TAKES.items() if f.startswith(k + '_') and os.path.exists(f'{CMU}/{f}.npz')]) for k in SUBJECTS})
clips, Q, H, D, C = [], [], [], [], []
for f, kind, name, t0, t1 in [(f, k, f, 0, 99) for f, k in sorted(FREE)] + [(f, 'take', n, a, b) for n, (f, a, b) in TAKES.items()]:
    if f not in A and not os.path.exists(f'{CMU}/{f}.npz'): print('NOT THERE', f); continue
    G, hip, ankle, ball, wrist, leg = [x[int(t0 * FPS):int(t1 * FPS)] if isinstance(x, np.ndarray) else x for x in person(f)]; n = len(G)
    # the floor: where the ankles are while the feet lie flat and still
    v = np.linalg.norm(np.gradient(ankle, axis=0), axis=2) * FPS; w = np.linalg.norm(np.gradient(ball, axis=0), axis=2) * FPS; low = ankle[..., 1] < np.percentile(ankle[..., 1], 5) + 0.05; k = low & (v < 0.3)
    if k.sum() < 4: k = low & (v < 0.8)
    up = np.percentile(ankle[..., 1][k], 35); rise = np.median((ankle - ball)[..., 1][k & (G[:, [16, 20], 1, 1] > 0.97)]) if (k & (G[:, [16, 20], 1, 1] > 0.97)).any() else 0.045
    T = hip - np.einsum('nij,j->ni', G[:, 0], HIP * [0, 1, 1] * leg); T[:, 1] += ANKLE * leg - up; ground = up - rise
    fw = G[:, 0, :, 2] + G[:, 3, :, 2]; lying = np.linalg.norm(fw[:, [0, 2]], axis=1) < 0.7; yaw = np.arctan2(fw[:, 0], fw[:, 2])
    if lying.any(): t = np.arange(n); ok = ~lying; u = np.unwrap(yaw[ok]); yaw = np.interp(t, t[ok], u)
    yaw = soft(np.unwrap(yaw), 0.28 * FPS); P = np.stack([soft(T[:, i], 0.22 * FPS) for i in (0, 2)], 1); sp = np.linalg.norm(np.gradient(P, axis=0), axis=1) * FPS; lim = (0.35 + 0.28 * sp)[:, None]
    # a point under the heel and one under the ball: down when it is at the floor and nearly still
    spot = lambda at, j, d: at + np.einsum('nkij,j->nki', G[:, [j, j + 4]], np.array(d)); hp, bp = spot(ankle, 16, [0, -up, -0.035]), spot(ball, 17, [0, -ground, 0.015]); slow = lambda p: np.linalg.norm(np.gradient(gaussian_filter1d(p, 0.7, axis=0), axis=0), axis=2) * FPS; lim = (0.22 + 0.2 * sp)[:, None]
    slab = np.array(LEVELS.get(name, (0,))); lev = slab[np.abs(np.minimum(hp[..., 1], bp[..., 1])[..., None] - slab).argmin(-1)]; hs, bs = slow(hp), slow(bp); hp[..., 1] -= lev; bp[..., 1] -= lev
    if len(slab) > 1: h = np.minimum(hp[..., 1], bp[..., 1])[np.minimum(hs, bs) < 0.08]; g = lev[np.minimum(hs, bs) < 0.08]; print(name, 'levels', [(float(l), round(float(np.median(h[g == l]) if (g == l).any() else 0), 3), int((g == l).sum())) for l in slab])
    heel = (hs < lim) & (hp[..., 1] < np.where(sp > 2, 0.03, 0.018)[:, None]); toe = (bs < lim) & (bp[..., 1] < np.where(sp > 2, 0.035, 0.022)[:, None]); 
    # the markers on some shoes sat askew: whoever stands on a foot stands on all of it, from just after the heel has met the floor until it leaves again
    tilt = np.degrees(np.arcsin(np.clip(-G[:, [16, 20], 1, 2], -1, 1)))
    for r in (0, 1):
        i = 0; d = heel[:, r] | toe[:, r]; near = ankle[:, r, 1] - up - lev[:, r] < 0.06
        while i < n:
            if not d[i]: i += 1; continue
            k = i
            while k < n and (d[k] or (k + 2 < n and d[k + 1:k + 3].any())): k += 1
            if k - i >= 7:
                t = -tilt[i:k, r]; mid = np.median(t[(k - i) // 3:max((k - i) // 3 + 1, 2 * (k - i) // 3)]); a = i + (0 if i == 0 else 3); e = k
                while e > a + 2 and t[e - 1 - i] < mid - 4: e -= 1
                if near[a:e].all(): heel[a:e, r] = toe[a:e, r] = True; heel[e:k, r] = False
            i = k
    on = heel | toe; on[-1] = on[-2]
    q = R.from_matrix(np.einsum('nji,nkjl->nkil', R.from_rotvec(np.stack([0 * yaw, yaw, 0 * yaw], 1)).as_matrix(), G).reshape(-1, 3, 3)).as_quat().reshape(n, 22, 4); q[q[..., 3] < 0] *= -1; Y = R.from_rotvec(np.stack([0 * yaw, yaw, 0 * yaw], 1)).as_matrix()
    off = np.einsum('nji,nj->ni', Y, np.stack([T[:, 0] - P[:, 0], T[:, 1], T[:, 2] - P[:, 1]], 1)) / leg
    d2 = np.diff(P, axis=0, append=(2 * P[-1:] - P[-2:-1])); step = np.stack([d2[:, 0] * np.cos(yaw) - d2[:, 1] * np.sin(yaw), d2[:, 0] * np.sin(yaw) + d2[:, 1] * np.cos(yaw), np.diff(yaw, append=2 * yaw[-1] - yaw[-2])], 1); step[:, :2] /= leg
    clips.append(dict(name=name, kind=kind, at=sum(len(x) for x in Q), n=n, **({'levels': [round(l / leg, 4) for l in LEVELS[name]]} if name in LEVELS else {}))); Q.append(q); H.append(off); D.append(step); 
    hv = np.linalg.norm(np.gradient(gaussian_filter1d(wrist, 1, axis=0), axis=0), axis=2) * FPS; palm = (wrist[..., 1] - (up - ANKLE * leg) < 0.115) & (hv < 0.3)
    C.append(on @ [1, 2] + heel @ [4, 8] + toe @ [16, 32] + palm @ [64, 128])
    print(f'{name:28s} heel {heel[:, 0].mean():.2f} {heel[:, 1].mean():.2f} ball {toe[:, 0].mean():.2f} {toe[:, 1].mean():.2f} {kind:5s} {n / FPS:5.1f}s speed {sp.min():.2f}..{sp.max():.2f} turn {np.degrees(yaw[-1] - yaw[0]):4.0f} hip {off[:, 1].min():.2f}..{off[:, 1].max():.2f} leg {leg:.3f} floor {up:.3f} stands {on[:, 0].mean():.2f} {on[:, 1].mean():.2f}')
Q, H, D, C = map(np.concatenate, (Q, H, D, C)); N = len(Q)
head = json.dumps(dict(fps=FPS, n=N, joints=soma.KEEP, clips=clips, thanks='Open Motion Project by ACCAD/The Ohio State University, CC BY 3.0; CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu (NSF EIA-0196217)'), separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
with open(OUT, 'wb') as f:
    f.write(struct.pack('<I', len(head)) + head); f.write((Q * 32767).round().astype('<i2').tobytes()); f.write((np.concatenate([H, D * 10], 1) * 8192).round().clip(-32767, 32767).astype('<i2').tobytes()); f.write(C.astype('u1').tobytes())
print(N, 'pictures,', N / FPS, 's', os.path.getsize(OUT) // 1024, 'KB')
