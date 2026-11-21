#!/bin/bash
# E30 watcher (login node): submits the smoke run, checks it, then submits and resubmits the two
# testA shards until both are complete, then the two testB shards (secondary split, as registered). It never cancels a job and never submits more than the
# account allows: it waits while the account already has 2 jobs (the account is shared).
# Start:  nohup bash scripts/e30_watch.sh > outputs/e30_watch.log 2>&1 &
# Watch:  tail -f outputs/e30_watch.log        Stop: kill <pid printed at start>  (or touch outputs/e30_watch.stop)
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard || exit 1
mkdir -p outputs/slurm
SPLITS="testA testB"; NS=2; MAXJOBS=2; SLEEP=300; MAXTRIES=4
# 47 shards each: two shards fit one 94-shard H100 NVL; the router with Qwen3-VL-8B peaked at 40,950 MiB (D1 bench)
GRES=${GRES:-shard:47}
SPLIT=testA
PY=/home/mazaveri/.conda/envs/specguard/bin/python
SMOKE=results/e30/runs/e30_${SPLIT}_shard0of${NS}_smoke.jsonl
log() { echo "$(date '+%F %T') $*"; }
log "watcher pid $$ splits $SPLITS shards $NS gres $GRES commit $(git rev-parse --short HEAD)"
expected() { $PY -c "n=sum(1 for _ in open('eval/sample_ids/e30_grefcoco_$2.jsonl'));print(len(range($1,n,$NS)))"; }
lines() { [ -f "$1" ] && wc -l < "$1" || echo 0; }
njobs() { squeue -u mazaveri -h 2>/dev/null | wc -l; }
running() { squeue -u mazaveri -h -n "$1" 2>/dev/null | wc -l; }
declare -A tries last
while true; do
  [ -f outputs/e30_watch.stop ] && { log "stop file found; exiting"; exit 0; }
  if ! squeue -u mazaveri -h >/dev/null 2>&1; then log "squeue failed; retry"; sleep $SLEEP; continue; fi
  # 1. smoke run (5 rows), checked before any full run
  if [ "$(lines $SMOKE)" -lt 5 ]; then
    if [ "$(running hum_e30smk)" -eq 0 ]; then
      if [ "${tries[smk]:-0}" -ge $MAXTRIES ]; then log "smoke failed $MAXTRIES times; see outputs/slurm/hum_e30smk_*.err; exiting"; exit 1; fi
      if [ "$(njobs)" -lt $MAXJOBS ]; then
        j=$(sbatch --parsable --job-name=hum_e30smk --gres=$GRES scripts/run_e30_e31.sh e30 $SPLIT 0 $NS "--limit 5")
        tries[smk]=$(( ${tries[smk]:-0} + 1 )); log "smoke submitted: job $j (try ${tries[smk]})"
      else log "waiting for a free job slot (account has $(njobs) jobs)"; fi
    fi
    sleep $SLEEP; continue
  fi
  if [ -z "$SMOKE_OK" ]; then
    bad=$($PY -c "
import json
r=[json.loads(l) for l in open('$SMOKE')]
bad=[x['id'] for x in r if x.get('error') or 'answer_boxes' not in x or 'vlm_boxes' not in x]
print(len(bad))")
    if [ "$bad" != "0" ]; then log "smoke has $bad bad rows; full run NOT submitted; exiting"; exit 1; fi
    SMOKE_OK=1; log "smoke passed: 5 rows, no error, router and VLM answers present"
  fi
  # 2. full shards, split by split, resubmitted until complete
  alldone=1
  for SP in $SPLITS; do
    spdone=1
    for s in $(seq 0 $((NS-1))); do
      f=results/e30/runs/e30_${SP}_shard${s}of${NS}.jsonl; want=$(expected $s $SP); have=$(lines $f); k=${SP}_$s
      if [ "$have" -ge "$want" ]; then continue; fi
      spdone=0; alldone=0
      if [ "$(running hum_e30_${SP}_s$s)" -eq 0 ]; then
        if [ "${tries[$k]:-0}" -ge $MAXTRIES ] && [ "$have" = "${last[$k]:-x}" ]; then
          log "$SP shard $s made no progress after $MAXTRIES submissions; exiting"; exit 1; fi
        if [ "$(njobs)" -lt $MAXJOBS ]; then
          j=$(sbatch --parsable --job-name=hum_e30_${SP}_s$s --gres=$GRES scripts/run_e30_e31.sh e30 $SP $s $NS)
          tries[$k]=$(( ${tries[$k]:-0} + 1 )); last[$k]=$have
          log "$SP shard $s submitted: job $j (try ${tries[$k]}, $have of $want rows done)"
        else log "$SP shard $s waiting for a free job slot ($have of $want rows)"; fi
      else log "$SP shard $s running: $have of $want rows"; fi
    done
    if [ "$spdone" -eq 0 ]; then break; fi        # finish one split before starting the next
    [ -f "outputs/e30_${SP}.complete" ] || { touch "outputs/e30_${SP}.complete"; log "$SP complete; analysis: $PY scripts/e30_e31_analyze.py --exp e30 --split $SP"; }
  done
  if [ "$alldone" -eq 1 ]; then log "all splits complete"; exit 0; fi
  sleep $SLEEP
done
