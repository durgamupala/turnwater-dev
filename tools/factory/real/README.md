# Real-photo test for vehicles, buildings and objects

An asset passes when a reviewer who has never seen it cannot pick our pictures out of a set of real photographs.

1. `photo_scene.py` photographs the **game glb** in a fully 3D outdoor scene (scanned ground and plants, sky photo, real
   camera). No pasted backplates. Unpack meshopt files first: `node tools/pipes/qa/unpack.mjs IN.glb OUT.glb`.
   **Use a place for blind tests**: `'{"place":"orchard","az":35,"dist":5}'`. The sky photo's own ground becomes the ground
   (`photo_ground.py`): the camera stands at the panorama's centre, the item's sun shadow, contact shadow and bounced light
   come from the render, and 3D blades, litter and soil stand only at the contact, coloured from the photo's pixels there.
   `python photo_scene.py list` prints the places with their good `view` ranges (panorama column behind the item) and light.
   Keep `eye` at 1.6, the height the panoramas were taken from. A building that brings its own patch of ground can leave it
   out with `"hide":["ground_bank","foot_grass"]`.
2. `blind_pack.py` shuffles our pictures among real photos of the same kind of thing: same size, same JPEG, neutral names.
3. A fresh reviewer agent labels each picture photo or render, with the reason. It gets only the folder, never the key,
   the item's history or the builder's opinion.
4. Pass: ours is called a photo as often as the real photos are, first at game distance, then close up. Every reason it
   gives for calling ours a render is a defect to fix in the recipe, not in the camera.

The camera finish is fixed for all items (places use `camera()` in `photo_ground.py`, the rest `camera_finish.py`); never blur, darken or crop to hide a defect. A pass here says the model and
materials are right. The game's own renderer is checked separately with `tools/factory/hall_audit.mjs`.

## Rig of 23 Dec, second round: measured against real photos

Places now give an off-centre item, slight roll, a second object near the frame's edge, wheel tracks, dust on the lowest part and
grass or stones pushed aside, without extra keys (`"natural": false` turns all of it off; keys are listed in `photo_ground.py`).
**Not blind-tested yet.** Do that with the controls before more model work.

Ground brightness over open ground beside it, read from the finished pictures (medians; real: 9 overcast, 8 sunny photos of carts, cars
and barrels, points placed by hand, spread is wide; ours: 3 + 3 before, 4 + 5 after, not all the same views):

| | contact | 5 cm | 20 cm | under it | cast shadow |
|---|---|---|---|---|---|
| real, overcast | .06 | .25 | .53 | .04 | - |
| ours before | .18 | .34 | .70 | .31 | - |
| ours now | .21 | .44 | .79 | .21 | - |
| real, sunny | .15 | .52 | .94 | .02 | .05 |
| ours before | .51 | .67 | .77 | .39 | .13 |
| ours now | .41 | .56 | .77 | .27 | .17 |

- The real overcast set is mostly low cars, which go nearly black below; an open cart on gravel (cart 00) reads .08 .25 .49 .27. Ours of
  the same kind (scan cart, lane) now reads .23 .45 .82 .33, so **our contact is still too light**.
- Same view, light only (no camera curve), before to now: car contact .25 to .19, under .27 to .21; scan cart .39 to .35, .51 to .43;
  barrel in the sun .66 to .54. The rest of what one sees comes from the steeper camera curve.
- What helped at the contact: a lower rim (a high one filled the dark wedge under a tyre), and `cavity()`, which hides the low sky
  between stones and blades.
- Whole picture, real cars/carts/barrels against ours before and now: darkest 1 % .02-.09, .08, .07; brightest 1 % .94-.97, .84, .91;
  colour strength .10-.19, .30, .24; brightness spread 1.2-1.5, .9, 1.0. Ours is still flatter and more colourful than the real ones.
- Controls: `/tmp/cur/scan_cart.glb` (scan, has white patches), Poly Haven `tree_stump_01` (scan) and `wine_barrel_01` (made by
  hand at high quality, **not** a scan: it is clean and even, so a failure on it may be the barrel's).

## Bare ground, third round of 23 Dec (not blind-tested yet)

Ground brightness over open ground, read from the finished pictures, contact / 5 cm / 20 cm / under. Real overcast: .06 .25 .53 .04 (mostly
low cars), the one clean open cart .08 .25 .49 .27; two others read .67 at the contact, so real carts vary a lot.

| | before | now |
|---|---|---|
| lane: ox cart | .23 .45 .81 .21 | .13 .42 .82 .20 |
| lane: scan wagon | .23 .45 .83 .33 | .15 .34 .66 .36 |
| lane: scan stump | .62 .66 .87 | .41 .61 .92 |
| farm_road: ox cart | .18 .41 .82 .17 | .09 .34 .79 .15 |
| farm_road: scan wagon | .12 .32 .70 .32 | .08 .23 .60 .32 |
| farm_road: scan stump | .58 .66 .88 | .41 .56 .94 |
| dirt_road (sun): ox cart | .73 .61 .91 .60 | .36 .45 .74 .60 |
| dirt_road (sun): scan wagon | .66 .88 .98 .53 | .47 .95 .95 .55 |

- Causes: wheels stood only 5 mm deep, and the tracks were drawn 30 % lighter right at the wheel. The ground's own colour was fine (0.10-0.14).
  Now wheels stand 13 mm (gravel) or 21 mm (earth) deep in ruts that are real geometry with pressed-up lips and crumbs (`ruts()`), lit by the scene.
- 20 cm out and under a cart hardly moved. That is what an open cart under a wide sky gives; nothing was painted on.
- Tracks follow the item's own wheels. A two-wheeled cart's tracks lie on the side away from its shafts, and it is framed to leave them room.
- `settle()` tips any two-wheeled cart until its shafts or tail touch, and prints the gaps. The ox cart always did rest on its yoke
  (3 mm off, now 0); from behind (az -40) the shafts are foreshortened and only look level.
- Item against ground, fine contrast from pixel to pixel: 13 real photos 1.25, ours 2.0 before, 1.3 now. The panorama was too soft, not the
  item too sharp: `crisper()` lifts the photo's own fine contrast. Broader contrast (1-5 px) is still 2.1 against 1.9.
- No second object on bare ground by default.

## Roads, fourth round of 23 Dec (not blind-tested yet)

| ground brightness: contact / 5 cm / 20 cm / under | before | now |
|---|---|---|
| lane: ox cart, same view | .13 .39 .79 .28 | .14 .39 .68 .26 |
| farm_road: ox cart, same view | .08 .31 .67 .16 | .23 .43 .67 .15 |

The lighter contact on farm_road is the new verge grass standing in front of the contact line; without it (`"verge_h":0`) it is .09 .30 .70 .16.

- Parking is the default on `lane`, `farm_road` and `dirt_road`: on the road's edge, along the road, tracks toward the camera, grass of the
  verge at the wheels. **It only happens when `view`, `sky_rot` and `look` are left out**, so drop `view` from test calls
  (`{"place":"lane","dist":5}`). `"park":"left"` or `"right"` picks the side, `"park":false` turns it off.
- Where the panorama does not allow it: `dirt_road` has a bare sand bank beside it, so no plants, and no place on its left (that edge is
  in the photo's own shade). `farm_road` left has a wide bare shoulder, grass starts 7.5 m out, so the item is small there; right is the default.
- Tracks: ruts 18 mm (gravel) or 24 mm (earth) deep with a higher lip, more and angular thrown-out stones, crisper edge, darker turned-up soil.
  They fade where a wheel stands on the verge. On farm_road and dirt_road they read at 420 px; in the lane the stones at the wheel do, the track itself only weakly.
- A four-wheeler's tracks also lie toward the camera, so a car seen from the front was backed in.
- Item against ground, contrast at 1-5 px: lane .24 to .23 (ground .11), farm_road .25 to .24 (ground .09). That is the ox cart's own cracked-wood
  texture; dust hardly moves it, and blurring it would hide it. Contrast in large shapes is not higher than the ground's (1.41 against 1.74, 1.45 against 1.45 stops).
- Colour, blue over green on the lower third: farm_road .71 to .66 (ground .51), lane .70 to .68 (ground .71). Road dust is .7 low down plus a thin film all over.
- Sun glints gave white dots with black rings: the sharpening in `camera()` and in `camera_finish.py` took a share of the glint's light from
  its neighbours. Now light is capped at 4 times white first, and a pixel loses at most a share of its own. `"natural": false` pictures
  therefore change very slightly (mean 0.9 of 255); the default scene without a place is identical byte for byte.
- Company in the orchard is cut by the frame's edge. The barrel's shadow was right (sun behind the camera on the left): it falls to the right and away, out of the picture.

## Light, dust and props, fifth round of 23 Dec (not blind-tested yet)

- `farmhouse` shadows: the photo's own (beehive, plane tree) are .19 to .26 of the sunlit lawn; ours were .12, now .16 (biplane) to
  .18 (cart), so still slightly darker (`shade_lift` 1.6 there). `woodside` .18 against .11 to .20 in its photo; `orchard` .25 to .28 against .44 and more, but that is half-shade under trees.
- Exposure is now also metered on the empty place, so a dark thatched cottage no longer burns out the lawn. Where the sun gives over 75 % of the
  light the camera opens large dark areas a little, as phones do (`fill`, .45). Both act on the whole picture.
- `farmhouse`: items longer than about 7 m (diagonal) stand by default at column 92 (past the fallen log), where the lawn is clear to 18 m. At 285-345 the reeds begin at 9 m, and
  a photo's upright reeds cannot carry a shadow that lies on flat ground. Pass `view` only for smaller or nearer items.
- `dirt_road`: the sun stood right behind the camera (170 degrees), which gave flat light and hid the shadow. Items now park on the left: sun from the side
  (105 to 115 degrees), lit front, long shadow across the road. Ruts 16 mm instead of 24, turned-up soil less dark.
- Dust: even coat with fine grain, densest low down, some in corners and on what faces up; .5 instead of .7. It also dulls gloss and metal where it lies.
- Grass at large size: the photo's own grass gets its fine contrast back (`crisp` 1 on grass too: .16 to .17 from pixel to pixel, real photos .17). Our
  blades are finer, lie down and get shorter along the shadow's edge (upright pale tips made a neat row there), and thin out in tufts
  over about 60 cm of sunlit grass. Items over 7 m now get blades along their shadow's edge as well.
- No company anywhere by default; `"company":"wine_barrel_01"` still works.

## Blind results so far (23 Dec) and what they mean

One of ours among five real photos per pack, a fresh reviewer each time. "phone" = 420 px wide, no enlarging; "large" = 1000 px, enlarging allowed.
All real photos were called real every time.

| Item | phone | large |
|---|---|---|
| Ox cart, round 3 (`cart_real.py`) | photo 62 %, spotted 86 % | spotted 92 %, 87 % |
| Museum scan of a real wagon, same rig (control) | spotted 62 %, spotted 84 % | not run |
| Stone cottage, round 3 (`cottage_real.py`) | spotted 77 %, 93 % | spotted 93 %, 96 % |
| Motor car (`motorcar_real.py`) | spotted 93 % | spotted 98 % |
| Biplane (`biplane_real.py`) | spotted 88 % | spotted 95 % |

- **Always run a scan of a real object as a control.** The real wagon's scan is spotted too, so part of the failure is the picture, not the
  model: a lone object in the middle of an empty place, weak contact shadow, no tracks, no clutter. The cart does about as well as the scan
  (two packs each, so this is a hint, not proof).
- Next step for the rig before more model rounds: real photos of lone objects as company, off-centre views, tracks, flattened grass,
  darker contact, a second object or something cut off by the frame.
- Model faults that remain: straight facets on curved metal at 25,000 triangles, wires that vanish, paint and brass without clear reflections,
  windscreen glass nobody can see, felt-like thatch, a yoke nobody recognises.

### Fixed scene (natural framing, company, tracks, dust, truer contact), phone size

| Item | sunny grass | sunny dirt road | overcast gravel or dirt |
|---|---|---|---|
| Scan of a real wagon (control) | photo 68 % | not run | spotted 85 % |
| Ox cart, round 3, same model as above | photo 90 %, 88 % (orchard, twice the same picture), 88 % (woodside) | spotted 84 % (shafts hang in the air) | spotted 68 % |
| Barrel (hand-modelled) | spotted 80 % | not run | spotted 88 % |
| Motor car, same model as above | spotted 80 % | spotted 88 % | spotted 93 % |

- One reviewer per cell entry, so these are hints. No large-size test in the fixed scene yet.
- The picture was a large part of the cart's failure: the same model went from spotted to photo on sunny grass.
- Overcast places and bare dirt still fail for the scan too, so they cannot judge a model yet.
- A two-wheeled cart must rest on its shafts, its tail or a prop. Level shafts in the air were the first reason given.
- The car fails where the cart passes, so the car model is at fault: no visible windscreen glass, paint and brass without reflections of the
  place, wheels, tyres and trunk all the same brown, no road dust, plain spare ring.

### After the ground fix (e784ad05) and car round 5 (4a305892)

| Item | place | size | verdict |
|---|---|---|---|
| Motor car, round 5 | orchard | phone | spotted 58 % ("a little better than a coin toss") |
| Motor car, round 5 | woodside | phone | spotted 77 % |
| Ox cart, round 3 | lane | phone | spotted 90 % |
| Ox cart, round 3 | farm_road | phone | spotted 88 % |
| Ox cart, round 3 | dirt_road | phone | spotted 75 % |
| Ox cart, round 3 | woodside | large | spotted 85 % |

- Cart: the yoke end was the first reason on both overcast roads (on both, the view puts it in the foreground), and second at large size.
  Then no readable hub or axle end, side and front boards that do not meet in a corner, vague bindings, one grey-brown for everything.
- Car: no readable front axle, springs or steering; short squashed tub; clean even bodywork; nothing else around it.

### Parked at the roadside (6e675e8b), car round 6 (f98b1097)

| Item | place | size | verdict |
|---|---|---|---|
| Ox cart, round 3 | lane, parked | phone | spotted 70 % |
| Ox cart, round 3 | farm_road, parked | phone | spotted 60 % ("close to a coin toss") |
| Motor car, round 6 | orchard | phone | spotted 84 % |
| Motor car, round 6 | woodside | phone | spotted 72 % |
| Motor car, round 6 | farm_road, parked | phone | spotted 73 % |
| Motor car, round 6 | woodside | large | spotted 95 % |

- Parking helped the cart. Making the car longer did not clearly help: the orchard view differs from round 5, so 58 % and 84 % are not a like-for-like pair.
- Our real cars are nearly all one famous make at busy shows, so "no make I recognise" and "no people" tell reviewers apart without looking at
  the model. Add real photos of lone cars of obscure makes to make the test fair.
- Pack models with moving parts with `pack_moving.mjs`.

### Ox cart round 4 (73419db0)

| place | size | verdict |
|---|---|---|
| woodside | phone | photo 93 % |
| lane (yoke in view) | phone | photo 60 % |
| farm_road (yoke in view, standing across the road) | phone | spotted 82 % |
| dirt_road, parked | phone | spotted 86 % |
| woodside | large | spotted 82 % |

- dirt_road: the prop legs are hidden behind the yoke in that view, so the shafts looked unsupported. farm_road: staged across the road, weak contact.
- Large: the hub's axle end, ring and pin melt together, rope strands cannot be followed, a side board is interrupted at the middle post, grass smears.

### Motor car round 7 (d44d79fb), against 14 real lone cars of obscure makes

| place | size | verdict |
|---|---|---|
| orchard | phone | photo 62 % |
| woodside | phone | spotted 58 % ("close to a coin toss") |
| farm_road, parked | phone | spotted 80 % |
| dirt_road, parked | phone | spotted 88 % (murky, evenly dusty car with no clear sunlit side) |
| woodside | large | spotted 92 % |
| farm_road | large | spotted 93 % |

- The comparison photos and the model changed together, so the gain cannot be split between them.
- Front running gear is the first reason in both farm_road reviews. On bare ground the rig's dust makes cloudy patches on wings and body.

### Biplane (18c0a899) and stone cottage round 3 (07a2b100) in the fixed scene

| Item | place | size | verdict |
|---|---|---|---|
| Biplane | orchard | phone | spotted 88 % |
| Biplane | farmhouse | phone | spotted 78 % |
| Stone cottage | orchard | phone | spotted 88 % |

- Biplane: struts that do not pair up, hardly any wires, a plain metal drum for a nose, no lettering, plain slab wings.
- Cottage: thatch one even fur without ridge, fixings or moss; near-identical small openings, no chimney, no sign of use.
- Rig: in `farmhouse` the sun shadows are nearly solid black with no grass in them.

### Third pass, 23 Dec: car round 8 (f428bcf2), cart round 5 (fee96651), biplane round 2 (f97f67eb), cottage round 4 (2b99f0ac)

| Item | phone | phone | large |
|---|---|---|---|
| Motor car | woodside spotted 66 % | farm_road spotted 75 % | orchard spotted 93 % |
| Ox cart | dirt_road **photo 64 %** | farm_road spotted 82 % (seen from the tail, tipped: "a jumble of planks") | woodside spotted 70 % |
| Biplane | farmhouse spotted 58 % ("coin toss") | gravel_yard spotted 82 % | gravel_yard spotted 93 % |
| Stone cottage | rail_yard spotted 74 % | orchard spotted 88 % | orchard spotted 92 % |

- Phone size keeps improving. Large size does not: car 98, 95, 92, 93, 93; biplane 95, 93; cottage 93, 96, 92. Only the cart moved (92, 87, 85, 82, 70).
  So modelling by recipe is aimed at phone size; close-ups of complex machines need real scans or another method.
- Cottage comparisons all show modern clutter (aerials, bins, signs), which gives ours away by itself. Use open-air museum houses instead.

### Phone-size round: cart round 5 from more sides, car round 9 (a644a375), biplane round 3 (1fc246ef)

| Item | place | verdict (phone size) |
|---|---|---|
| Ox cart | farmhouse, front quarter | **photo 90 %** |
| Ox cart | orchard, rear quarter | **photo 73 %** |
| Ox cart | farm_road, standing mid-road | spotted 72 % |
| Ox cart | lane, standing mid-road, from the front | spotted 80 % |
| Motor car | orchard | **photo 88 %** |
| Motor car | woodside | spotted 70 % (steering wheel far behind the screen, even brown wear) |
| Motor car | orchard, rear quarter | spotted 70 % (tyres on the grass, no tracks, soft light) |
| Motor car | farm_road, parked | spotted 80 % (front ironwork still a dark tangle) |
| Biplane | farmhouse, rear quarter | **photo 80 %** |
| Biplane | farmhouse, front quarter | spotted 60 % ("a weak lean") |
| Biplane | orchard | spotted 72 % (wires, strut layout) |

- Seen from the front, both machines are still weaker than from the side or rear.

### Stone cottage round 5 (cd01c2e5), against 14 real thatched houses without modern clutter

| place | size | verdict |
|---|---|---|
| woodside | phone | **photo 72 %** |
| orchard | phone | spotted 80 % |
| orchard, other side | phone | spotted 80 % |
| rail_yard | phone | spotted 88 % (house darker and browner than the washed-out yard) |
| orchard, other side | large | spotted 93 % |

- Thatch and stone still too even: real roofs show repairs, plants on the ridge, patches; real walls show big corner stones and stones of different colour.
- Rig: the shadow at the left of the orchard view has a ruler-straight lower edge and crosses the tree trunk as a flat tint.
- Several reviewers recognised the real museum houses, which helps them. Mix in less famous ones.
