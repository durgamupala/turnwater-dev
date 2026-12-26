#!/usr/bin/env bash
# The copy of the sample for friends, on a hidden page of the site (nothing links to it, search engines are asked to stay away).
# bash lab/preview/friends_copy.sh BUILT_FOLDER PAGE_NAME [push]   Without "push" it only prepares the commit and shows it. The home page and all else stay as they are.
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); IN=$(cd "$1" && pwd); NAME=$2; [[ $NAME =~ ^[a-z0-9-]{10,40}$ ]] || { echo "bad page name"; exit 1; }
grep -q 'noindex,nofollow' "$IN/index.html" || { echo "no noindex"; exit 1; }
if grep -rIlE '[A-Za-z0-9._%+-]+@(gmail|icloud|outlook|yahoo|hotmail)\.|claude\.ai/code|sk-[A-Za-z0-9]{20}|RUNPOD' "$IN"; then echo "private things in these files: stopped"; exit 1; fi
if find "$IN" -type f -size +95M | grep .; then echo "too big for the site"; exit 1; fi
cd "$R"; git fetch -q --depth 1 origin gh-pages; W=$(mktemp -d); git worktree add -q --detach "$W" FETCH_HEAD; trap 'git -C "$R" worktree remove --force "$W"' EXIT
mkdir -p "$W/p"; rm -rf "${W:?}/p/$NAME"; cp -r "$IN" "$W/p/$NAME"; sed -i 's/<meta name="claude:search"[^>]*>//' "$W/p/$NAME/index.html"
cd "$W"; git add -A "p/$NAME"; git -c core.quotepath=off diff --cached --stat | tail -4; git diff --cached --name-only | grep -v "^p/$NAME/" && { echo "something else would change: stopped"; exit 1; }
if [ "${3:-}" = push ]; then git commit -qm "Add an unlisted copy of the short sample for friends"; git push -q origin HEAD:gh-pages; echo "up: https://turnwater.app/p/$NAME/ in a few minutes"; else echo "ready, not sent"; fi
