#!/bin/bash
# type check of the battles and the city
cd "$(dirname "$0")/../.."; N=${LIBS:-$HOME/b/node_modules}; T=$(mktemp -d); R=$PWD
echo "{\"compilerOptions\":{\"noEmit\":true,\"strict\":true,\"target\":\"es2022\",\"module\":\"esnext\",\"moduleResolution\":\"bundler\",\"allowImportingTsExtensions\":true,\"skipLibCheck\":true,\"lib\":[\"es2022\",\"dom\",\"dom.iterable\"],\"types\":[],\"paths\":{\"three\":[\"$N/@types/three\"]}},\"include\":[\"$R/game/src/inch/duel/*.ts\",\"$R/game/src/inch/city/*.ts\"]}" > $T/tsconfig.json; $N/.bin/tsc -p $T/tsconfig.json
