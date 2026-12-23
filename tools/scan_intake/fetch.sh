#!/bin/bash
# fetch.sh URL OUT : download with back-off
for k in 1 2 3 4 5 6 7 8; do c=$(curl -sL -m 170 -o "$2" -w '%{http_code}' "$1"); [ "$c" = 200 ] && exit 0; sleep 10; done; echo "FAIL $c $1"; exit 1
