# People factory (supervisor: thread "Run the people factory with a supervisor", 21 Dec)

One person at a time through fixed stages; a fresh reviewer agent gates each person; every fix becomes a recipe step.
- factory.sh PERSON_ENV [FROM_STAGE]  stages rig > face > hair > dress > compose > review > hide_look > pack > review
- review.sh GLB ID TAG               6 m phone 8-side sheet + close-up sheet into project files factory/verdicts/ID/
- reviewer_prompt.md, DEFECT_CHECKLIST.md  what the fresh reviewer is told and hunts
- hide_look.py IN.glb OUT.glb        STEP (21 Dec, after reviewer: tunic = felt sweater, leggings = tights):
  fresh unique UVs per garment, baked mottled smoked-hide colour, worn hem band, stitched seams, legging ties +
  knee/ankle wrinkles, matte (sheen 0, roughness .75-.92). Run on the composed figure BEFORE the phone pack.
  Knobs HL_TUNIC HL_LEGS HL_SKIP HL_RES HL_MOTTLE HL_EDGE HL_SEAM HL_KNEE HL_NSTR HL_TIES HL_ROUGH HL_FMT(AUTO keeps formats).
- far.py / closeup.py from the tribe thread, plus ROTONLY (game binds clips rotation-only) and VIEWS.
Inbox for candidates: project files turnwater/people/factory/inbox/<person>/<version>.glb + .txt
