#!/bin/bash
# run.sh ref out size steps seed prompt : loops short slot jobs, releasing the slot between steps
cd /tmp/lab/out/e_generate/tmp; for k in $(seq 14); do [ -f $2 ] && break; /tmp/lab/slot ./retex_gen_step.sh "$@" 2>>run.log; grep -aE "SAVED|EXIT|RESUME" gen.log | tr '\n' ' ' >> run.log; echo "$(date +%T)" >> run.log; done
