#!/bin/bash
# Tests for jobfilter.sh: bash tools/pipes/pod/test_jobfilter.sh  (exit 0 = all pass)
cd "$(dirname "$0")"; . ./jobfilter.sh; T=$(mktemp); fail=0
cat > $T <<'Q'
setup: bash setup.sh
planetv6: bash planet/run.sh
bld40@p89: bash bld.sh
project-thread-g4lufs.planet2106: cd /w/br/g4lufs && bash planet/run.sh 2106
project-thread-g4lufs.planet2107: cd /w/br/g4lufs && bash planet/run.sh 2107
project-thread-4pjhwi.hw22a: cd /w/br/4pjhwi && bash run.sh hw22a
project-thread-5p68ll.fx60: cd /w/br/5p68ll && bash fx.sh
project-thread-5p68ll.setup: cd /w/br/5p68ll && bash setup2.sh
Q
chk() { local want="$1" got; got=$(pod_filter $T | cut -d: -f1 | tr '\n' ' '); [ "$got" = "$want" ] || { echo "FAIL [$2] want '$want' got '$got'"; fail=1; }; }
# 1. ONLY (old main-queue-only form) now reaches branch queue lines, keeps setup, drops everything else
ONLY='planet2106|planet2107'; ONLY_ALL=''; pod_filter_norm
chk "setup project-thread-g4lufs.planet2106 project-thread-g4lufs.planet2107 project-thread-5p68ll.setup " "ONLY folds into ONLY_ALL"
# 2. ONLY_ALL with one job
ONLY=''; ONLY_ALL='hw22a'; pod_filter_norm; chk "setup project-thread-4pjhwi.hw22a project-thread-5p68ll.setup " "ONLY_ALL one job"
# 3. a name that is a prefix of another must not match it (planet210 != planet2106)
ONLY=''; ONLY_ALL='planet210'; pod_filter_norm; chk "setup project-thread-5p68ll.setup " "no prefix match"
# 4. FILTERED launch whose filter arrived empty (mangled env) must be refused, not run every queue
ONLY=''; ONLY_ALL=''; FILTERED=1; pod_filter_norm; pod_filter_ok && { echo "FAIL [empty filter accepted]"; fail=1; }
FILTERED=1; ONLY_ALL='hw22a'; pod_filter_ok || { echo "FAIL [good filter refused]"; fail=1; }
# 5. no filter, not FILTERED = round-robin pod runs everything
FILTERED=0; ONLY=''; ONLY_ALL=''; pod_filter_ok || { echo "FAIL [plain pod refused]"; fail=1; }
[ "$(pod_filter $T | wc -l)" = 8 ] || { echo "FAIL [plain pod should keep all 8]"; fail=1; }
# 6. base64 round trip of a regex with | ( ) as launch.py sends it
r='setup|hw21b|hwrefs3'; b=$(printf %s "$r" | base64 -w0); [ "$(echo "$b" | base64 -d)" = "$r" ] || { echo "FAIL [b64]"; fail=1; }
rm -f $T; [ $fail = 0 ] && echo "jobfilter tests: PASS"; exit $fail
