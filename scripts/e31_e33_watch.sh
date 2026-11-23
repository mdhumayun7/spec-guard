#!/bin/bash
# Watcher for E31, E32 and E33 (login node; registered in docs/experiments.md before any job).
# Order: E33 smoke (5 rows, checked) -> E32 confirmation run, E33 testA (2 shards), E33 conf ->
#        E31 smoke (5 rows, checked) -> E31 full. At most 2 jobs on the shared account; never cancels.
# When every job is complete it runs each registered analysis once, stdout archived, and stops.
# Start: nohup bash scripts/e31_e33_watch.sh > outputs/e31_e33_watch.log 2>&1 &
# Stop:  touch outputs/e31_e33_watch.stop
# Hold:  HOLD_UNTIL="2026-11-23 11:30" nohup bash scripts/e31_e33_watch.sh >> ... &   (no submission before that time,
#        e.g. while a job slot of the shared account is lent to its other user)
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard || exit 1
mkdir -p outputs/slurm
PY=/home/mazaveri/.conda/envs/specguard/bin/python
MAXJOBS=2; SLEEP=300; MAXTRIES=4
log() { echo "$(date '+%F %T') $*"; }
lines() { [ -f "$1" ] && wc -l < "$1" || echo 0; }
njobs() { squeue -u mazaveri -h 2>/dev/null | wc -l; }
running() { squeue -u mazaveri -h -n "$1" 2>/dev/null | wc -l; }
smoke_ok() {  # every row present, no error, an answer field present
  $PY -c "
import json,sys
r=[json.loads(l) for l in open('$1')]
bad=[x for x in r if x.get('error') or not any(k in x for k in ('vlm_boxes','answer_boxes'))]
sys.exit(0 if len(r)>=5 and not bad else 1)" 2>/dev/null; }
# name | output file | expected rows | gres | command
JOBS=(
"hum_e33smk|results/e33/runs/e33_testA_shard0of2_smoke.jsonl|5|shard:30|scripts/run_e33.sh testA 0 2 --limit=5"
"hum_e32_conf|results/e32/runs/e32_conf_shard0of1.jsonl|4000|shard:70|scripts/run_e30_e31.sh e32 conf 0 1"
"hum_e33_testA_s0|results/e33/runs/e33_testA_shard0of2.jsonl|9600|shard:30|scripts/run_e33.sh testA 0 2"
"hum_e33_testA_s1|results/e33/runs/e33_testA_shard1of2.jsonl|9600|shard:30|scripts/run_e33.sh testA 1 2"
"hum_e33_conf|results/e33/runs/e33_conf_shard0of1.jsonl|4000|shard:30|scripts/run_e33.sh conf 0 1"
"hum_e31smk|results/e31/runs/e31_shard0of1_smoke.jsonl|5|shard:72|scripts/run_e30_e31.sh e31 - 0 1 --limit=5"
"hum_e31|results/e31/runs/e31_shard0of1.jsonl|1142|shard:72|scripts/run_e30_e31.sh e31 - 0 1"
)
HOLD=$(date -d "${HOLD_UNTIL:-1970-01-01}" +%s) || exit 1
declare -A tries last checked
log "watcher pid $$ commit $(git rev-parse --short HEAD); ${#JOBS[@]} jobs; no submission before ${HOLD_UNTIL:-now}"
while true; do
  [ -f outputs/e31_e33_watch.stop ] && { log "stop file found; exiting"; exit 0; }
  if ! squeue -u mazaveri -h >/dev/null 2>&1; then log "squeue failed; retry"; sleep $SLEEP; continue; fi
  alldone=1
  for spec in "${JOBS[@]}"; do
    IFS='|' read -r name file want gres cmd <<< "$spec"
    have=$(lines "$file")
    if [ "$have" -ge "$want" ]; then
      if [[ "$name" == *smk ]] && [ -z "${checked[$name]}" ]; then
        if smoke_ok "$file"; then checked[$name]=1; log "$name passed"
        else log "$name has a bad row; nothing after it is submitted; exiting"; exit 1; fi
      fi
      continue
    fi
    alldone=0
    # dependencies: everything waits for the E33 smoke; E31 full waits for the E31 smoke
    if [ "$name" != "hum_e33smk" ] && [ -z "${checked[hum_e33smk]}" ]; then continue; fi
    if [ "$name" = "hum_e31" ] && [ -z "${checked[hum_e31smk]}" ]; then continue; fi
    if [ "$(running $name)" -gt 0 ]; then log "$name running: $have of $want"; continue; fi
    if [ "${tries[$name]:-0}" -ge $MAXTRIES ] && [ "$have" = "${last[$name]:-x}" ]; then
      log "$name made no progress after $MAXTRIES submissions; exiting"; exit 1; fi
    if [ "$(date +%s)" -lt "$HOLD" ]; then log "$name waiting: hold until $HOLD_UNTIL ($have of $want rows)"; continue; fi
    if [ "$(njobs)" -lt $MAXJOBS ]; then
      j=$(sbatch --parsable --job-name=$name --gres=$gres ${cmd//--limit=5/--limit 5})
      tries[$name]=$(( ${tries[$name]:-0} + 1 )); last[$name]=$have
      log "$name submitted: job $j (try ${tries[$name]}, $have of $want rows)"
    fi
  done
  if [ "$alldone" -eq 1 ]; then
    log "all jobs complete; running the registered analyses once"
    for s in conf testA testB; do
      $PY scripts/e32_e33_analyze.py --split $s > results/e32/e32_e33_${s}_analyze_stdout.txt 2>&1; log "E32/E33 $s analysis exit $?"
    done
    $PY scripts/e30_e31_analyze.py --exp e31 > results/e31/e31_analyze_stdout.txt 2>&1; log "E31 analysis exit $?"
    exit 0
  fi
  sleep $SLEEP
done
