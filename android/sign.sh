#!/usr/bin/env bash
# Sign the CI's unsigned Turnwater bundle with the private upload key.
# usage: KS=/path/turnwater-upload.jks PW=... ./sign.sh out/turnwater-unsigned.aab OUTDIR
set -euo pipefail
IN=$1; OUT=$2; HERE=$(cd "$(dirname "$0")" && pwd); mkdir -p "$OUT"
cp "$IN" "$OUT/turnwater.aab"
jarsigner -sigalg SHA256withRSA -digestalg SHA-256 -keystore "$KS" -storepass "$PW" -keypass "$PW" "$OUT/turnwater.aab" turnwater-upload
# Universal test APK from the same bundle (what Play would install), signed with the upload key.
java -jar "$HERE/out/bundletool.jar" build-apks --overwrite --bundle="$OUT/turnwater.aab" --output="$OUT/t.apks" --mode=universal \
  --ks="$KS" --ks-pass=pass:"$PW" --ks-key-alias=turnwater-upload --key-pass=pass:"$PW"
(cd "$OUT" && unzip -o -q t.apks universal.apk && mv universal.apk turnwater-test.apk && rm t.apks)
java -jar "$HERE/out/apksigner.jar" verify --print-certs "$OUT/turnwater-test.apk" | grep SHA-256
