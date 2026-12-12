#!/bin/bash
# Pod helper: fetch the works thread's unoptimised machine glbs (agole claude/project-thread-an5ipy works_bl/:
# <id>_bl.glb + <id>.fit.json) into DIR, for run_houses.sh WORKS=DIR. Auth as boot.sh does (GH1/GH2 env); never logs a token.
#   bash fetch_works.sh DIR
D=$1; rm -rf $D.git; mkdir -p $D
for t in "$GH1" "$GH2"; do
  [ -n "$t" ] || continue; h=$(printf 'x-access-token:%s' "$t" | base64 -w0)
  if GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader GIT_CONFIG_VALUE_0="Authorization: Basic $h" \
     git clone -q --depth 1 --filter=blob:none --sparse -b claude/project-thread-an5ipy https://github.com/durgamupala/agole $D.git > /dev/null 2>&1; then
    GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.https://github.com/.extraHeader GIT_CONFIG_VALUE_0="Authorization: Basic $h" git -C $D.git sparse-checkout set works_bl > /dev/null 2>&1
    cp $D.git/works_bl/* $D/ 2>/dev/null; echo "WORKS_FETCH $(ls $D/*_bl.glb 2>/dev/null | wc -l) glbs"; exit 0
  fi
done
echo "WORKS_FETCH failed (no token worked) - rooms keep their placeholder machines"; exit 0
