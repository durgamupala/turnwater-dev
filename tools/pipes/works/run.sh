#!/bin/bash
# Infrastructure and machines pipeline: bridges, wells, roads, docks... and kilns, wheels, mills, cranes, engines
# (works/specs/*.json, hand-written items with real proportions). Same path and gates as vehicles and inventions:
# works/forms.py builds them inside invent/craft.py from hand-made parts + scans (baked); lod -> works/fit_works.py
# (does it WORK, on the Veyra engines: bridge load, crank force, flywheel spin; moving parts cut out as their own
# nodes and swept for jams) -> delight -> meshopt -> studio + field shots -> white patches -> photo bar vs real photos
# with a real scanned control -> colour / tops / sheen / pasted -> qa/use_gate.py (ITEM_CHECKLIST.md).
#   bash run.sh RESULTS_DIR [id ...]
# Needs the Veyra engines (agole branch veyra-engines-1128, tools/veyra): $VEYRA, else fetched once with the pod's
# GitHub token into /workspace/veyra (sparse: engines + data only).
P=$(cd "$(dirname "$0")" && pwd)
for f in $P/*.py; do python3 -m py_compile $f || exit 1; done
for f in $P/*.sh $(dirname $P)/invent/run.sh; do [ "$(grep -v HEREDOC $f | grep -c "<<'PY'")" = "$(grep -c '^PY$' $f)" ] || { echo "HEREDOC MISMATCH $f"; exit 1; }; done
if [ -z "$VEYRA" ]; then
  export VEYRA=/workspace/veyra/tools/veyra
  if [ ! -f $VEYRA/engines/structures.py ]; then
    # 16 Dec: boot.sh now exports its token header for every git call (GIT_CONFIG_COUNT); adding a second
    # Authorization header made GitHub answer 400 (works5q/5r died). Use boot's header when it is set, else the tokens.
    for t in boot "$GH1" "$GH2"; do
      rm -rf /workspace/veyra
      if [ "$t" = boot ]; then
        [ -n "${GIT_CONFIG_COUNT:-}" ] || continue
        git clone -q --depth 1 --filter=blob:none --sparse -b veyra-engines-1128 https://github.com/durgamupala/agole /workspace/veyra \
          && git -C /workspace/veyra sparse-checkout set tools/veyra/engines tools/veyra/data && break
      else
        [ -n "$t" ] || continue; h=$(printf 'x-access-token:%s' "$t" | base64 -w0)
        env -u GIT_CONFIG_COUNT -u GIT_CONFIG_KEY_0 -u GIT_CONFIG_VALUE_0 git -c http.https://github.com/.extraHeader="Authorization: Basic $h" clone -q --depth 1 --filter=blob:none --sparse -b veyra-engines-1128 https://github.com/durgamupala/agole /workspace/veyra \
          && env -u GIT_CONFIG_COUNT -u GIT_CONFIG_KEY_0 -u GIT_CONFIG_VALUE_0 git -C /workspace/veyra -c http.https://github.com/.extraHeader="Authorization: Basic $h" sparse-checkout set tools/veyra/engines tools/veyra/data && break
      fi
    done
  fi
fi
python3 -c "import sys; sys.path.insert(0, '$P'); import function; S, Pp, p = function.engines(); print('VEYRA engines', p)" || { echo "WORKS_FAIL no Veyra engines"; exit 1; }
# reference photos: Commons first (13 Dec: requests now carry the turnwater.app contact), then the tagged oil:/met:/nasa: alternatives;
# REF_SOURCE=openverse or openimages to switch
REF_SOURCE=${REF_SOURCE:-commons} SPECS=$P/specs IMG=0 CRAFTS=${CRAFTS:-2} exec bash "$(dirname $P)/invent/run.sh" "$@"
