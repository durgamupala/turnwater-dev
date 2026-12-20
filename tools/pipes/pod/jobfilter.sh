#!/bin/bash
# Job filter for single-purpose pods (20 Dec). Sourced by boot.sh, tested by test_jobfilter.sh.
# pod_filter_norm: ONLY is folded into ONLY_ALL (one rule: a filter matches job names in EVERY queue, main and
#   branch, 'slug.' prefix ignored; setup always kept). Old ONLY matched the main queue only, so a thread's own
#   queue.d lines never ran (p102 20 Dec), and a mangled ONLY silently ran every queue.
# pod_filter_ok: a launch that asked for a filter (FILTERED=1) must arrive with a non-empty one, else the pod stops.
# pod_filter FILE: print the lines of FILE (a queue.all) that the filter keeps (all lines when no filter).
pod_filter_norm() {
  if [ -n "$ONLY" ]; then ONLY_ALL="${ONLY_ALL:+$ONLY_ALL|}$ONLY"; ONLY=""; fi
  export ONLY ONLY_ALL
}
pod_filter_ok() { [ "${FILTERED:-0}" != 1 ] || [ -n "$ONLY_ALL" ]; }
pod_filter() {
  if [ -n "$ONLY_ALL" ]; then grep -E "^([A-Za-z0-9_-]+\.)?(setup|$ONLY_ALL)(@[a-z0-9]+)?: " "$1" || true; else cat "$1"; fi
}
