#!/bin/bash
# Kin engine CPU env. torch 2.11 (2.16 dropped torch.jit.load, which SOMA's MHR backend needs).
# download.pytorch.org is blocked in containers: plain PyPI torch works on CPU.
set -e
V=${KIN_VENV:-/tmp/kin}
python3 -m venv "$V"
"$V/bin/pip" -q install "torch==2.11.0" py-soma-x mhr anny trimesh scipy pillow
echo "kin env ready: $V/bin/python"
