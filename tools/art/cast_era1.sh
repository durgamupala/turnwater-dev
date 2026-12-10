#!/bin/sh
# Era I cast in hides: the Peasant outfit re-dyed as buckskin (hide_tex.py), a fur mantle, bare feet.
# The Walker (a traveller from another time) and the Unturner keep their Ranger gear.
#   BASE=.../Universal\ Base\ Characters[Standard] OUTF=.../Modular\ Character\ Outfits\ -\ Fantasy[Standard] GT=gltf-transform sh tools/art/cast_era1.sh
set -e
PY=${PY:-/tmp/bpyenv/bin/python}; GT=${GT:-gltf-transform}; OUTD=public/models/people; T=$(mktemp -d)
python3 -I tools/art/hide_tex.py "$OUTF/Exports/glTF (Godot-Unreal)/Outfits/T_Peasant_BaseColor.png" "$T/hide.png" public/tex/brown_leather_d.webp
export HIDE_TEX="$T/hide.png"
mk() { # name sex skin hair hairColour textureSize
  "$PY" tools/art/people_q.py -- "$BASE" "$OUTF" "$1" "$2" "$3" "$2_Peasant" "$4" hide "$5" "$T/$1.glb" >/dev/null 2>&1
  $GT resize "$T/$1.glb" "$T/$1.r.glb" --width "$6" --height "$6" >/dev/null && $GT webp "$T/$1.r.glb" "$T/$1.w.glb" >/dev/null && $GT meshopt "$T/$1.w.glb" "$OUTD/$1.glb" >/dev/null
  ls -la "$OUTD/$1.glb"
}
mk ama Female Dark Hair_Buns 2a1a12 1024
mk kel Male Dark Hair_Beard+Hair_Buzzed 1a120c 512
mk toma Male Light Hair_SimpleParted+Hair_Beard 4a3020 512
mk senn Female Light Hair_Long 5a3a22 512
mk ira Female Dark Hair_BuzzedFemale 1a120c 512
