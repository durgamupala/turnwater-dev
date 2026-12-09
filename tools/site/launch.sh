#!/bin/bash
# Put the game on turnwater.app (root of branch gh-pages), replacing the holding page. Keeps CNAME and the /play preview.
# Run only with the owner's go-ahead (launch: Monday 14 Dec 2026).   bash tools/site/launch.sh
set -e
TW=$(cd "$(dirname "$0")/../.." && pwd); cd "$TW"
npm run build
git fetch -q origin +gh-pages:refs/remotes/origin/gh-pages
rm -rf /tmp/twlaunch && git worktree prune && git worktree add -q -f /tmp/twlaunch origin/gh-pages
cd /tmp/twlaunch
find . -mindepth 1 -maxdepth 1 ! -name .git ! -name play ! -name CNAME -exec rm -rf {} +
cp -a "$TW/dist/." . && echo turnwater.app > CNAME && cp index.html 404.html
git add -A && git commit -qm "Launch: Turnwater, chapter one, on turnwater.app" && git push -q origin HEAD:gh-pages
echo LAUNCHED
