# Band man (era I hides) on an HSRD scan, 21 Dec

Scan HSR0042-Body-018 (adult man, all-black outfit), rigged with scan_rig.py on a toned D body.
- cls_bone.py + rast.py: class map from bone weights (a black outfit defeats colour classes): Head/neck skin, hands top (dropped), feet shoe, hair = dark Head top.
- tone.py: D body texture toned to the scan skin by median ratio (D was far paler).
- Rig flags: RIG_REST=neck_01,Head RIG_NECK_SMOOTH=60 RIG_CUT=3 RIG_NECK_SWAP=1 RIG_NECK_SWAP_JAW_CM=1 (hands cut; D hands used, DRESS_DROP_HANDS=0).
- Garments: wear_man.json (crew coat), wear_man_shoes_leggings.json (slimmer moccasin shaft/toe, legging folds).
- wenv.sh / wchain.sh / mrun.sh: env, dress chain, 8 sides + close-ups. Paths are /tmp scratch: copy and edit.
- Neck: DRESS_NECKWRAP=1 DRESS_NECKWRAP_CUTONLY=1 cuts the torn scan throat; the toned D neck shows under the crew neckline.
  (The built wrap and a funnel-neck coat were tried: rest-pose scan head and D neck do not line up, the funnel swallowed the chin.)
- Hair: scan_fibres --crown-z -0.015 --shell-smooth 24 --shell-in 0.012 (grey flakes = scan highlights failing the luma test; pulling a jagged shell made shards).
- Hands: pose_idle POSE_FINGERS_CURL=12 (straight splayed D rest fingers read as claws).
