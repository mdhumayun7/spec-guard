#!/bin/bash
# Per-job peak GPU memory. Resolves this job's PIDs through SLURM rather than
# by name, so two jobs of the same kind sharing a node are not conflated - the
# failure that made the Phase 1 pgrep-based logger unusable.
#
#   source scripts/gpumem_logger.sh ; gpumem_start [interval_s]
#   ... work ...
#   gpumem_stop        # prints "gpumem_peak_mib <N>" and writes $GPUMEM_FILE
GPUMEM_FILE="${GPUMEM_FILE:-outputs/slurm/gpumem_${SLURM_JOB_ID:-local}.txt}"

gpumem_sample() {
  local pids
  pids=$(scontrol listpids "${SLURM_JOB_ID}" 2>/dev/null | awk 'NR>1{print $1}')
  [ -z "$pids" ] && return
  nvidia-smi --query-compute-apps=pid,used_memory --format=csv,noheader,nounits 2>/dev/null \
    | awk -v plist="$(echo $pids | tr ' ' ',')" -F', *' '
        BEGIN{ n=split(plist,a,","); for(i=1;i<=n;i++) mine[a[i]]=1 }
        ($1 in mine){ s+=$2 } END{ if (s>0) print s }'
}

gpumem_start() {
  local iv="${1:-5}"
  : > "$GPUMEM_FILE"
  ( while true; do
      v=$(gpumem_sample); [ -n "$v" ] && echo "$(date +%s) $v" >> "$GPUMEM_FILE"
      sleep "$iv"
    done ) &
  GPUMEM_PID=$!
  echo "[gpumem] logging this job's PIDs every ${iv}s -> $GPUMEM_FILE"
}

gpumem_stop() {
  [ -n "$GPUMEM_PID" ] && kill "$GPUMEM_PID" 2>/dev/null
  local peak n
  peak=$(awk '{if($2>m)m=$2}END{print m+0}' "$GPUMEM_FILE" 2>/dev/null)
  n=$(wc -l < "$GPUMEM_FILE" 2>/dev/null)
  echo "gpumem_peak_mib ${peak:-0}  samples ${n:-0}  file $GPUMEM_FILE"
}
