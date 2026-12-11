# Humans: several people pipelines side by side (thread "Build realistic people pipeline", 11 Dec)

Same test characters (people/people.json: ama, walker, elder) through every approach, judged by the same gates
(people/rig.py motion gates, qa/photo_ref.py photo bar with a REAL scanned person as control, colour/patch gates).
The winner becomes the main path; good parts of the others are folded in. Bodies come out as a BASE LAYER
(fitted underclothes, bare feet, nothing baked on) so tools/pipes/wear (clothing thread) dresses them per era.

| id | approach | licence | status |
|----|----------|---------|--------|
| A  | Z-Image concept -> TRELLIS.2 -> people/rig.py (people/run.sh, owned by the build thread) | Apache-2.0 / MIT | rig PASS (ama, walker); photo bar contrast fails |
| B  | MakeHuman base mesh + macro targets (param/mh_body.py, param/to_glb.py) -> people/rig.py | CC0 assets (MPFB2 data) | rig PASS ama/walker/elder (stretch 1.67-1.95, ref 2.16) with SKIRT_BONES=0 GARMENT_BLEND=0.3; no skin texture yet |
| C  | Real scans HSRD-100 (digitalrealitylab/HSRD-100 on Hugging Face) | CC-BY-4.0 (credit Digital Reality Lab) | control for the photo bar; texture + face source |
| D  | B's clean topology posed onto a C scan, scan colour baked to MakeHuman UVs, head shape shrinkwrapped | CC0 + CC-BY | building |

Motion: Quaternius CC0 clips (people/assets/motion.glb) now; CMU mocap (free for any use) next. MPFB2 ships a CMU rig map.
Not used (licence): SMPL/SMPL-X and everything built on them (LHM, PSHuman...), AMASS, THuman, Bandai Namco motion (NC), Hunyuan3D.
GNM Head (google/gnm-v3, Apache-2.0) is a candidate for the full-realism face track.

Data: MPFB2 data = `git clone --depth 1 https://github.com/makehumancommunity/mpfb2` -> src/mpfb/data. HSRD files are LFS on
us.aws.cdn.hf.co, which this container cannot reach: fetch on the pod.
