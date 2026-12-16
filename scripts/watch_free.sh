#!/bin/bash
# E40/E41 watcher (amendment 8 resources). Submits each item only when a node in partition gpu has the
# requested shards free and the account has fewer than 2 jobs, so the job starts at once and never holds the
# head of the queue. If a submitted job has not started within 10 minutes it is cancelled (it is this
# watcher's own job) and retried later. Items are run in order; a started item is recorded and never
# resubmitted. Log: outputs/slurm/watch_free.log
#   bash scripts/watch_free.sh            run
#   bash scripts/watch_free.sh --dry-run  show free shards and what would happen, submit nothing
cd "$(dirname "$0")/.." || exit 1
LOG=outputs/slurm/watch_free.log
STATE=outputs/slurm/watch_free.state
DRY=0; [ "$1" = "--dry-run" ] && DRY=1
mkdir -p outputs/slurm; touch "$STATE"
# name|shards|mem|time|E40_ARGS
ITEMS=(
  "l2_sam31|70|192G|12:00:00|--task link2 --model sam3.1 --evict"
  "e41|70|256G|72:00:00|--task e41 --model sam3.1 --evict"
)
log() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }

max_free() {  # largest number of free shards on one usable node of partition gpu
  local best=0 n line cfg alloc f
  for n in $(sinfo -h -p gpu -N -o "%N" | sort -u); do
    line=$(scontrol show node "$n" -o)
    echo "$line" | grep -qE "State=[A-Z+]*(DOWN|DRAIN|FAIL|MAINT)" && continue
    cfg=$(echo "$line" | grep -oP 'CfgTRES=\S*gres/shard=\K[0-9]+')
    alloc=$(echo "$line" | grep -oP 'AllocTRES=\S*gres/shard=\K[0-9]+')
    [ -z "$cfg" ] && continue
    f=$((cfg - ${alloc:-0}))
    [ "$DRY" = 1 ] && echo "  $n: $f of $cfg shards free" >&2
    [ "$f" -gt "$best" ] && best=$f
  done
  echo "$best"
}

for item in "${ITEMS[@]}"; do
  IFS='|' read -r NAME SH MEM TL ARGS <<< "$item"
  grep -qx "$NAME" "$STATE" && { log "skip $NAME (already started)"; continue; }
  while true; do
    NJ=$(squeue -h -u "$USER" | wc -l)
    MF=$(max_free)
    if [ "$NJ" -lt 2 ] && [ "$MF" -ge "$SH" ]; then
      if [ "$DRY" = 1 ]; then echo "would submit: $NAME ($SH shards; max free $MF; account jobs $NJ)"; exit 0; fi
      J=$(sbatch --parsable --gres=shard:"$SH" --mem="$MEM" --time="$TL" --job-name="$NAME" \
          "--export=ALL,E40_ARGS=$ARGS" scripts/run_e40_video_pervideo.sh </dev/null 2>>"$LOG")
      if [ -z "$J" ]; then log "sbatch failed for $NAME; retry in 5 min"; sleep 300; continue; fi
      log "submitted $NAME as $J ($SH shards, $MEM, $TL; max free $MF)"
      ST=""
      for k in $(seq 1 20); do ST=$(squeue -h -j "$J" -o "%t"); [ "$ST" != "PD" ] && break; sleep 30; done
      if [ "$ST" = "PD" ]; then
        scancel "$J"; log "$NAME ($J) still pending after 10 min; cancelled so as not to hold the queue; retry later"
        sleep 300; continue
      fi
      echo "$NAME" >> "$STATE"; log "$NAME ($J) started (state $ST)"; break
    fi
    if [ "$DRY" = 1 ]; then echo "would wait: $NAME needs $SH (max free $MF; account jobs $NJ)"; exit 0; fi
    sleep 300
  done
done
log "all items started; watcher exits"
