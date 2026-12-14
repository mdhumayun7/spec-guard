#!/bin/bash
# Watcher for the E40 smoke chain. Submits the given scripts/run_e40_video.sh argument sets one at a time, each only
# after our previous job has left the queue and while the account holds fewer than 2 jobs (running plus pending:
# AssocMaxSubmitJobLimit). Never cancels or modifies any job. Retries a failed sbatch every 5 minutes.
# Usage: bash scripts/watch_e40.sh <job id to wait for> "<E40_ARGS 1>" "<E40_ARGS 2>" ...
set -u
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
LOG=outputs/slurm/e40_watch.log
PREV="${1:?first job id to wait for}"; shift
echo "$(date '+%F %T') watcher started, waiting for $PREV, ${#} job(s) to submit" | tee -a "$LOG"
for ARGS in "$@"; do
  while squeue -h -j "$PREV" 2>/dev/null | grep -q . || [ "$(squeue -h -u mazaveri | wc -l)" -ge 2 ]; do sleep 60; done
  while true; do
    J=$(sbatch --parsable --gres=shard:34 --export=ALL,E40_ARGS="$ARGS" scripts/run_e40_video.sh 2>>"$LOG")
    [ -n "$J" ] && break
    echo "$(date '+%F %T') sbatch failed for [$ARGS], retry in 5 min" | tee -a "$LOG"; sleep 300
  done
  echo "$(date '+%F %T') submitted $J [$ARGS] after $PREV" | tee -a "$LOG"
  PREV=$J
done
echo "$(date '+%F %T') watcher finished; last job $PREV" | tee -a "$LOG"
