# Item checklist (every pipeline, every item)

The owner set this list on 11 Dec. An item ships only when every line holds. The last step of every pipeline is
`qa/use_gate.py`, which checks the whole list automatically:

    python3 tools/pipes/qa/use_gate.py ITEM.glb --verdict ITEM_verdict.json --json OUT.json

`qa/item_requirements.json` sets what each type needs. Add a type the first time you make one.

## 1. Its own real ways of use
- [ ] Every way a real person uses this kind of thing is a use point or a moving node in the glb (glTF extras `tw`).
      Examples: sit, lie, open (door, lid, cap, flap), switch (light, power, tap), pour, drink, eat, peel, cut, cook,
      wash, place, watch, drive, ride. Work it out for each item. Nobody should have to spell it out.
- [ ] Moving parts swing or slide clear of the rest. The check sweeps them in 10 degree steps (household/use_check.py).
- [ ] It stands up and does not tip over. Seats, beds and handles are the right height and size for a person.

## 2. What belongs in it or with it
- [ ] The host lists its contents in root tw `contents`. Each one is a usable item in its own right:
      - Fridge: drinks you open, pour and drink (water, milk, juice) and food you eat and prepare (eggs, cheese,
        butter, yoghurt, fruit).
      - Stove: pan or kettle. Sink: soap and sponge. Table: plates and cups. Coffee machine: cup and beans.
      - Era I bowls: food. Hearth: its tools. Bed: fleece or blanket.
- [ ] Each listed content is modelled: its own node (tw `content`, `id`) with real geometry, not just a line in the list.
      use_gate `modelled` FAILS a label for the types in item_requirements `contents_modelled` and WARNs for the rest
      (`USE_GATE_MODELLED=all` makes it strict everywhere). Tests: `python3 tools/pipes/qa/tests/contents_faults.py`.
- [ ] Features the type requires: a car has music, cup holders, seat belts, horn, wipers and mirrors. A bike has a bell and brakes.
- [ ] Packaging is original. No real brand names or logos anywhere, including names and extras.

## 3. Looks real (the shared gates)
- [ ] Real-photo bar (qa/photo_ref.py): judged beside real photos of the thing. A real scanned control goes through
      the same shot and must pass first.
- [ ] CPU photo pre-check before any pod job (qa/precheck.sh SUBJECTS.json OUT): queue only items it marks PASS or NO_REFS.
- [ ] Object colour against real objects (qa/colour_gate.py).
- [ ] Tops against sides: the tops do not go white or grey (UPMASK shot).
- [ ] Sheen: dry materials have low specular in the glb (qa/low_spec.py).
- [ ] Not pasted (qa/paste_gate.py): it has contact shadow, the same focus as the ground beside it, grain, and a broken base edge.
- [ ] No white patches in its textures (qa/patches.py).
- [ ] The geometry use check passes (the pipeline's use check).
- [ ] Real-world rules (qa/world_rules.py, verdict key `world`, missing = FAIL): no solid passes through another in any
      pose or motion frame (qa/penetrate.py: hands in thighs, limbs through body, items in furniture or ground), it rests
      on its support (no floating, not sunk), it stays standing under gravity, walls stop a walker and doors open before
      anyone passes (buildings), liquids stay in containers, and it settles into the ground like a real thing (qa/settle.py:
      bears on enough of its underside within 2 cm of embed, shots and game place it at that depth, never on one vertex).
- [ ] No visible defects (qa/defects.py, being calibrated 11 Dec): hands, faces, hair, shoes, garment type, pose,
      white patches, floating, pasted, interpenetration, judged by a vision model against real photos.

## 4. Shown to the owner
- [ ] Only items whose use_gate result is PASS are shown. Ours is shown large, beside real photos, with an honest note.

See LESSONS.md for why each line exists.
