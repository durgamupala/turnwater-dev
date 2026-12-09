#!/bin/sh
# Compress every model in public/models with meshopt (about 3-4x smaller); three.js decodes it (src/loader.ts).
# Needs @gltf-transform/cli 4.2.1 (npm i @gltf-transform/cli@4.2.1 in a scratch folder; pass its bin as $GT).
set -e
GT=${GT:-gltf-transform}
for f in public/models/*.glb; do
  $GT meshopt "$f" "${f%.glb}.packed.glb" >/dev/null && mv "${f%.glb}.packed.glb" "$f"
done
ls -la public/models
