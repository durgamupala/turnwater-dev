#!/bin/bash
# bash one.sh WORK NAME : rest, hidden, simplify for one figure
cd "$(dirname "$0")"; python3 rest.py $1 $2 > /dev/null && python3 hidden.py $1 $2 && node simplify.mjs $1/$2_rest.json $1/$2_0.json > /dev/null
