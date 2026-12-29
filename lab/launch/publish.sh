#!/bin/bash
# Puts a built public copy at turnwater.app/<name>/. Nothing else on the site changes.
#   publish.sh BUILT_FOLDER inch            prepares the commit and stops (nobody sees anything)
#   publish.sh BUILT_FOLDER inch push       sends it: PUBLIC. Only on Raju's own word
#   publish.sh back inch [push]             the state before: takes the last "An Inch:" commit back (first opening: the address is gone again; later: the version before)
# Files of the version before stay one time longer, because a phone may keep the old page for 10 minutes.
set -e; S=/home/user/site; R=$(cd "$(dirname "$0")/../.." && pwd); A=$1; N=$2; [[ "$N" =~ ^[a-z0-9-]+$ ]] || { echo "name?"; exit 1; }
git -C "$R" fetch -q --depth 5 origin gh-pages; [ -d $S ] || git -C "$R" worktree add -q --detach $S FETCH_HEAD; git -C $S reset -q --hard; git -C $S clean -qfd; git -C $S checkout -q --detach "$(git -C "$R" rev-parse FETCH_HEAD)"; WAS=$(git -C $S rev-parse HEAD)
if [ "$A" = back ]; then C=$(git -C $S log -1 --format=%H --grep="^An Inch:" -- $N); [ -n "$C" ] || { echo "nothing to take back"; exit 1; }; git -C $S revert --no-edit $C >/dev/null
else [ -f "$A/index.html" ] && [ -f "$A/version.json" ] || { echo "$A is no built copy"; exit 1; }; ! grep -q '127\.0\.0\.1' "$A"/index.html $(ls "$A"/f/*.js) || { echo "a test copy, not for the public"; exit 1; }; V=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['version'])" "$A/version.json")
 if [ -f $S/$N/version.json ]; then python3 - $S/$N "$A" <<'P'
import sys,re,os
site,new=sys.argv[1:]; main=re.search(r"s\.src = '([^']+)'",open(site+'/index.html').read())[1]; need=set(re.findall(r'f/[0-9a-f]{12}\.\w+',open(f'{site}/{main}').read()))|{main}
[os.remove(f'{site}/f/{f}') for f in os.listdir(site+'/f') if 'f/'+f not in need]
P
 fi; mkdir -p $S/$N; cp -r "$A"/. $S/$N/; git -C $S add -A $N; git -C $S diff --cached --quiet && { echo "same as what is there"; exit 0; }; git -C $S commit -q -m "An Inch: $V at /$N/" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_018GYdxUM4E5K2hny5tWH19J"; fi
[ -z "$(git -C $S diff --name-only $WAS HEAD -- . ":!$N")" ] || { echo "something outside $N changed"; exit 1; }
echo "before $WAS, now $(git -C $S rev-parse HEAD); $(git -C $S diff --shortstat $WAS HEAD); whole site $(git -C $S ls-tree -r -l HEAD | awk '{s+=$4}END{printf "%d MB", s/1e6}') of 1000"
if [ "$3" = push ]; then for k in 2 4 8 16; do git -C $S push -q origin HEAD:gh-pages && exit 0; sleep $k; done; exit 1; else echo "prepared, not sent"; fi
