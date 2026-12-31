#!/bin/bash
# bash all.sh WORK [names] : needs dumps (dump.cjs) and the game's page on 127.0.0.1:5210; about a minute for all five
cd "$(dirname "$0")"; W=$1; shift; N=${*:-adam victor rosa senior tove}; G=../../../game
for n in $N; do (python3 rest.py $W $n >/dev/null && node simplify.mjs $W/${n}_rest.json $W/${n}_0.json >/dev/null && python3 unwrap.py $W $n) & done; wait; node bake.cjs $W $N
for n in $N; do python3 fitfolk.py $G/public/next/army.bin $W $n $G/public/next & done; wait
