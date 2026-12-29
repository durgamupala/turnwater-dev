#!/bin/bash
# every battle, side by side
cd "$(dirname "$0")"; for p in plain B1,B1both,B2,B3 B4,B5,B6 B7,B8,B9; do node --no-warnings run.ts $p > /tmp/inch_$p.txt 2>&1 & done; wait; cat /tmp/inch_plain.txt /tmp/inch_B*.txt | cut -c1-175
