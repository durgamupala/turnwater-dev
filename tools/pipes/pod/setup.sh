#!/bin/bash
# One-time setup on a rented GPU machine (runpod/pytorch image): ComfyUI + the free models, Blender 4.5 LTS,
# gltf-transform, CLIP for the quality check. Safe to run twice (markers in /workspace/.done-*).
set -e; W=/workspace; cd $W; export DEBIAN_FRONTEND=noninteractive PIP_ROOT_USER_ACTION=ignore
step() { [ -f $W/.done-$1 ] && return 0; echo "== setup $1 $(date -u +%T)"; "$@" && touch $W/.done-$1; }

apt_() { apt-get update -qq && apt-get install -y -qq xz-utils libxi6 libxkbcommon0 libsm6 libxrender1 libgl1 libegl1 fonts-dejavu-core git-lfs > /dev/null; }
comfy_() {
  [ -d ComfyUI ] || git clone -q --depth 1 https://github.com/comfyanonymous/ComfyUI
  pip install -q -r ComfyUI/requirements.txt
  pip install -q -U "huggingface_hub[hf_xet]" hf_transfer open_clip_torch scipy
  pip install -q rembg onnxruntime || echo "rembg install failed (framing gate will skip)"
}
models_() {
  python3 - <<'EOF'
import os, shutil
from huggingface_hub import hf_hub_download
M = '/workspace/ComfyUI/models'
files = [
 ('Comfy-Org/Pixal3D', 'vae/trellis_2_texture_vae_bf16.safetensors', 'vae'),
 ('Comfy-Org/Pixal3D', 'vae/trellis_2_shape_vae_bf16.safetensors', 'vae'),
 ('Comfy-Org/Pixal3D', 'clip_vision/dino_v3_L_naf_fp32.safetensors', 'clip_vision'),
 ('Comfy-Org/Pixal3D', 'diffusion_models/pixal3d_int8_convrot.safetensors', 'diffusion_models'),
 ('Comfy-Org/TRELLIS.2', 'diffusion_models/trellis_2_int8_convrot.safetensors', 'diffusion_models'),
 ('Comfy-Org/MoGe', 'geometry_estimation/moge_2_vitl_normal_fp16.safetensors', 'geometry_estimation'),
 ('Comfy-Org/BiRefNet', 'background_removal/birefnet.safetensors', 'background_removal'),
 ('Comfy-Org/z_image_turbo', 'split_files/text_encoders/qwen_3_4b.safetensors', 'text_encoders'),
 ('Comfy-Org/z_image_turbo', 'split_files/diffusion_models/z_image_turbo_bf16.safetensors', 'diffusion_models'),
 ('Comfy-Org/z_image_turbo', 'split_files/vae/ae.safetensors', 'vae'),
]
for repo, f, d in files:
  dst = os.path.join(M, d, os.path.basename(f))
  if os.path.exists(dst): continue
  os.makedirs(os.path.dirname(dst), exist_ok=True)
  p = hf_hub_download(repo, f, cache_dir='/workspace/hf')
  os.symlink(p, dst); print('got', dst, flush=True)
EOF
}
blender_() {
  curl -sL https://download.blender.org/release/Blender4.5/blender-4.5.4-linux-x64.tar.xz -o b.tar.xz && tar xf b.tar.xz && rm b.tar.xz && mv blender-4.5.4-linux-x64 blender
}
node_() {
  curl -sL https://nodejs.org/dist/v22.12.0/node-v22.12.0-linux-x64.tar.xz -o n.tar.xz && tar xf n.tar.xz && rm n.tar.xz && mv node-v22.12.0-linux-x64 node
  mkdir -p gt && cd gt && PATH=$W/node/bin:$PATH npm i -s @gltf-transform/cli@4.2.1 > /dev/null
}
export HF_HUB_ENABLE_HF_TRANSFER=1
step apt_
step comfy_ &
step blender_ &
step node_ &
wait
step models_
echo SETUP_OK
