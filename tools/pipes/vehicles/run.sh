#!/bin/bash
# Vehicles pipeline: era vehicles (vehicles/specs/*.json, hand-written items with real proportions) through the same
# path and gates as the inventions: forms.py builds them inside invent/craft.py from hand-made parts + scans, baked;
# lod -> fit_vehicle.py (floats with payload / freeboard, mass from density, pulling height) -> delight -> meshopt ->
# studio + field shots -> white-patch audit -> photo bar vs real photos with a real scanned control.
#   bash run.sh RESULTS_DIR [id ...]
# RR_EYE=1 (16 Dec): eye-height camera for vehicle field shots (hatchback: realness level, luma/contrast stat gaps cleared);
# a spec photo.cam_elev still wins (CAM_ELEV set disables it). Shared prop_shot keeps it opt-in for other pipelines.
RR_EYE=${RR_EYE:-1} SPECS=$(cd "$(dirname "$0")" && pwd)/specs IMG=${IMG:-0} CRAFTS=${CRAFTS:-2} exec bash "$(cd "$(dirname "$0")" && pwd)/../invent/run.sh" "$@"
