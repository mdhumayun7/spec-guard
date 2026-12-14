#!/bin/bash
# Chain watcher. Reads a chain file (name|script|shards|export|gate) and submits one job at a time: each step waits
# until our previous job has left the queue and the account holds fewer than 2 jobs (AssocMaxSubmitJobLimit), then
# evaluates its gate; a failed gate skips the step and is logged. Never cancels or modifies any job.
# Usage: bash scripts/watch_chain.sh <chain file> <job id to wait for first>
set -u
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
CHAIN="${1:?chain file}"; PREV="${2:?first job id}"
LOG=outputs/slurm/chain_watch.log
echo "$(date '+%F %T') chain watcher started on $CHAIN, waiting for $PREV" | tee -a "$LOG"
grep -v '^#' "$CHAIN" | grep -v '^$' | while IFS='|' read -r NAME SCRIPT SHARDS EXP GATE; do
  while squeue -h -j "$PREV" 2>/dev/null | grep -q . || [ "$(squeue -h -u mazaveri | wc -l)" -ge 2 ]; do sleep 60; done
  if [ -n "$GATE" ] && ! bash -c "$GATE" >>"$LOG" 2>&1; then
    echo "$(date '+%F %T') SKIP $NAME: gate failed [$GATE]" | tee -a "$LOG"; continue
  fi
  while true; do
    J=$(sbatch --parsable --gres=shard:"$SHARDS" --export="ALL,$EXP" "$SCRIPT" 2>>"$LOG")
    [ -n "$J" ] && break
    echo "$(date '+%F %T') sbatch failed for $NAME, retry in 5 min" | tee -a "$LOG"; sleep 300
  done
  echo "$(date '+%F %T') submitted $NAME as $J ($SCRIPT, $SHARDS shards, $EXP)" | tee -a "$LOG"
  PREV=$J
done
echo "$(date '+%F %T') chain watcher finished" | tee -a "$LOG"
