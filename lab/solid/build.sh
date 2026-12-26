#!/bin/bash
# makes solid.js, which goes into any page of the game: page.addScriptTag({ path: 'lab/solid/solid.js' })
cd "$(dirname "$0")/../../game" && NODE_PATH=node_modules npx esbuild ../lab/solid/solid.ts --bundle --format=iife --minify --outfile=${1:-/tmp/solid.js}
