P=/home/user/turnwater-dev/tools/inch/kitchen
for h in morning evening; do nice python3 $P/bake.py u.blend b2 $h 3072 22 2>&1 | grep --line-buffered -E "^(sky|lamp)|Error"; done
for h in morning evening; do nice python3 $P/probe.py k.blend b2/probe_$h.hdr $h >/dev/null 2>&1; done; ls -la b2
