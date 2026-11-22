#!/bin/bash
# Runs once testA is complete: waits until both testA shard files hold 9,600 rows and no testA job is
# left, then runs the registered E30 analysis on testA (once) and starts the watcher for testB.
# Start: nohup bash scripts/e30_after_testA.sh > outputs/e30_after_testA.log 2>&1 &
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard || exit 1
PY=/home/mazaveri/.conda/envs/specguard/bin/python
log() { echo "$(date '+%F %T') $*"; }
lines() { [ -f "$1" ] && wc -l < "$1" || echo 0; }
log "waiting for testA (pid $$)"
while true; do
  a=$(lines results/e30/runs/e30_testA_shard0of2.jsonl); b=$(lines results/e30/runs/e30_testA_shard1of2.jsonl)
  j=$(squeue -u mazaveri -h -o "%j" 2>/dev/null | grep -c -E '^hum_e30_s[01]$|^hum_e30_testA_s[01]$')
  if [ "$a" -ge 9600 ] && [ "$b" -ge 9600 ] && [ "$j" -eq 0 ]; then break; fi
  sleep 300
done
log "testA complete ($a + $b rows); running the registered analysis"
if [ -f results/e30/e30_testA_results.json ]; then
  log "results/e30/e30_testA_results.json already exists; analysis not run again"
else
  $PY scripts/e30_e31_analyze.py --exp e30 --split testA > results/e30/e30_testA_analyze_stdout.txt 2>&1
  log "analysis exit $?; output archived in results/e30/e30_testA_analyze_stdout.txt"
fi
GRES=shard:70 nohup bash scripts/e30_watch.sh >> outputs/e30_watch.log 2>&1 &
log "testB watcher started (pid $!)"
