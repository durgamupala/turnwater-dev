#!/bin/bash
# the ten small things of the nights as pictures: game/public/foot/nights/*.webp
cd "$(dirname "$0")/../../game" && NODE_PATH=node_modules npx esbuild ../lab/nights/things.ts --bundle --format=iife --outfile=/tmp/things.js --log-level=warning && NODE_PATH=$(npm root -g) node ../lab/nights/make.cjs "$PWD/public/foot/nights" "$1"
