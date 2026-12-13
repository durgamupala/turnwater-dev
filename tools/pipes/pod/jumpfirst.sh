#!/bin/bash
# start jumpfirst.py once per pod; mark every jumpd guard line done so the other keys' copies never cost a turn
W=/workspace; P=$1
for k in main $(grep -v '^#' $W/src/tools/pipes/pod/branches.txt | sed 's#.*/##'); do
  [ $k = main ] && n=jumpd@$P || n=$k.jumpd@$P; grep -qx "$n" $W/.jobs-done || echo "$n" >> $W/.jobs-done
done
pgrep -f pod/jumpfirst.py > /dev/null && exit 0
POD=$P setsid nohup python3 $W/src/tools/pipes/pod/jumpfirst.py > $W/jumpfirst.log 2>&1 < /dev/null &
sleep 2; pgrep -f pod/jumpfirst.py && echo JUMPFIRST_ON
