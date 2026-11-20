#!/bin/bash
# E24 watcher (login node). Every 5 minutes: submits the next E24 stage whose inputs are complete,
# keeping at most 2 jobs of this user in the queue (cluster limit). Stops on the first stage that
# leaves the queue without its output (FAILED, needs a person), except that a job ended from outside
# (sacct state CANCELLED, NODE_FAIL or PREEMPTED) is resubmitted, at most twice per stage; its marker
# is kept as <stage>.job.<state>_<jobid>. At the end it archives the records and runs the registered
# analysis. It never changes a script, a registration or an archived file.
# v2 (2026-11-20): automatic resubmission after an external cancellation (job 33779 was cancelled).
# v3 (2026-11-20): every stage requests 51 shards. Jobs 33779, 33783 and 33793 (Qwen generation,
#   shard:25) were each cancelled by root at the same batch (programs 729-736). Batch sizes and
#   decoding are unchanged.
#   nohup bash scripts/e24_watch.sh > outputs/e24_watch.log 2>&1 &
# Status: tail outputs/e24_watch.log ; one-line summary in ~/e24_status.txt
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard || exit 1
M=outputs/e24_watch; mkdir -p "$M"
[ -f "$M/b0.job" ] || echo 33757 > "$M/b0.job"
[ -f "$M/gen_ds.job" ] || echo 33758 > "$M/gen_ds.job"
grep -E "c5_ds|c1_ds" configs/e24_cells.txt > "$M/cells_ds.txt"
grep -E "c5_q7" configs/e24_cells.txt > "$M/cells_q7.txt"

nl() { [ -f "$1" ] && wc -l < "$1" || echo 0; }
has() { local f; for f in $1; do [ "$(nl "$f")" -eq "$2" ] && return 0; done; return 1; }
summ() { ls outputs/runs/*e7_modern_$1/summary.json >/dev/null 2>&1; }
DSR=DeepSeek-Coder-V2-Lite

done_b0()     { [ -f results/phase2a_e14/e14_modern_refcoco_testB_summary.json ] && [ -f results/phase2a_e14/e14_modern_refcocop_testB_summary.json ]; }
done_gen_ds() { has "outputs/runs/*m1_refcoco_testB_${DSR}_depth_desc_greedy/programs.jsonl" 5095 && has "outputs/runs/*m1_refcoco_testB_${DSR}_base_greedy/programs.jsonl" 5095 \
             && has "outputs/runs/*m1_refcoco+_testB_${DSR}_depth_desc_greedy/programs.jsonl" 4889 && has "outputs/runs/*m1_refcoco+_testB_${DSR}_base_greedy/programs.jsonl" 4889; }
done_gen_q7() { has "outputs/runs/*m1_refcoco_testB_7B_depth_desc_greedy/programs.jsonl" 5095 && has "outputs/runs/*m1_refcoco+_testB_7B_depth_desc_greedy/programs.jsonl" 4889; }
done_tgen_rc()  { [ -f results/e22/tests_refcoco_testB_meta.json ]; }
done_tgen_rcp() { [ -f "results/e22/tests_refcoco+_testB_meta.json" ]; }
done_exec_ds() { local c x; for c in c5_ds c1_ds; do for x in refcoco refcocop; do summ e24_${c}_${x}_testB || return 1; done; done; }
done_exec_q7() { summ e24_c5_q7_refcoco_testB && summ e24_c5_q7_refcocop_testB; }
done_archive() { python -c "import json,sys; sys.exit(0 if len(json.load(open('results/e24/records/MANIFEST.json')))==6 else 1)" 2>/dev/null; }
done_tx() { local c; for c in c5_ds c1_ds c5_q7; do [ "$(nl results/e24/test_exec_e24_${c}_$1_testB.jsonl)" -eq "$2" ] || return 1; done; }
done_tx_rc()  { done_tx refcoco 5095; }
done_tx_rcp() { done_tx refcocop 4889; }

pre_none()    { true; }
pre_exec_ds() { done_gen_ds; }
pre_exec_q7() { done_gen_q7; }
pre_tx_rc()   { done_archive && done_tgen_rc; }
pre_tx_rcp()  { done_archive && done_tgen_rcp; }

cmd_b0()       { sbatch --parsable --gres=shard:51 scripts/run_e24_b0.sh; }
cmd_gen_ds()   { SPLIT=testB sbatch --parsable --gres=shard:51 --job-name=hum_e24_gen_ds scripts/run_grid_gen_v4.sh deepseek "refcoco refcoco+" "api_depth_desc.prompt api.prompt"; }
cmd_tgen_rc()  { sbatch --parsable --gres=shard:51 --job-name=hum_e24_tgen_rc scripts/run_e22_gen.sh refcoco testB; }
cmd_tgen_rcp() { sbatch --parsable --gres=shard:51 --job-name=hum_e24_tgen_rcp scripts/run_e22_gen.sh refcoco+ testB; }
cmd_gen_q7()   { SPLIT=testB sbatch --parsable --gres=shard:51 --job-name=hum_e24_gen_q7 scripts/run_grid_gen_v4.sh qwen7b "refcoco refcoco+" "api_depth_desc.prompt"; }
cmd_exec_ds()  { sbatch --parsable --gres=shard:51 --job-name=hum_e24_exec_ds scripts/run_e7.sh modern "$M/cells_ds.txt"; }
cmd_exec_q7()  { sbatch --parsable --gres=shard:51 --job-name=hum_e24_exec_q7 scripts/run_e7.sh modern "$M/cells_q7.txt"; }
cmd_tx_rc()    { sbatch --parsable --gres=shard:51 --job-name=hum_e24_tx_rc scripts/run_e24_testexec.sh refcoco; }
cmd_tx_rcp()   { sbatch --parsable --gres=shard:51 --job-name=hum_e24_tx_rcp scripts/run_e24_testexec.sh refcoco+; }

# Priority order. Prerequisite of each stage in PRE.
STAGES="b0 gen_ds tgen_rc tgen_rcp gen_q7 exec_q7 exec_ds tx_rc tx_rcp"
declare -A PRE=([b0]=pre_none [gen_ds]=pre_none [tgen_rc]=pre_none [tgen_rcp]=pre_none [gen_q7]=pre_none
                [exec_q7]=pre_exec_q7 [exec_ds]=pre_exec_ds [tx_rc]=pre_tx_rc [tx_rcp]=pre_tx_rcp)

echo "$(date '+%F %T') watcher started"
while true; do
  queued=$(squeue -h -u mazaveri -o "%j") || { echo "$(date '+%F %T') squeue failed; retry in 60 s"; sleep 60; continue; }
  free=$((2 - $(echo -n "$queued" | grep -c .)))
  status=""
  for s in $STAGES; do
    if "done_$s"; then status="$status $s:done"; continue; fi
    if echo "$queued" | grep -qx "hum_e24_$s"; then status="$status $s:queued"; continue; fi
    if [ -f "$M/$s.job" ]; then
      jid=$(cat "$M/$s.job")
      st=$(sacct -j "$jid" -X -n -o State%30 2>/dev/null | head -1 | awk '{print $1}')
      tries=$(ls "$M/$s.job."* 2>/dev/null | wc -l)
      if [[ "$st" =~ ^(CANCELLED|NODE_FAIL|PREEMPTED)$ ]] && [ "$tries" -lt 2 ]; then
        mv "$M/$s.job" "$M/$s.job.${st}_${jid}"
        echo "$(date '+%F %T') $s: job $jid ended as $st (external, not an error); resubmitting (retry $((tries + 1)) of 2)"
      else
        echo "$(date '+%F %T') FAILED: $s (job $jid, sacct state '${st:-unknown}', earlier retries $tries) left the queue without its output; watcher stops"
        echo "$(date '+%F %T') FAILED $s job $jid state ${st:-unknown}" > ~/e24_status.txt
        exit 1
      fi
    fi
    if [ "$free" -gt 0 ] && "${PRE[$s]}"; then
      jid=$("cmd_$s")
      if [[ "$jid" =~ ^[0-9]+$ ]]; then
        echo "$jid" > "$M/$s.job"; free=$((free - 1)); status="$status $s:submitted($jid)"
        echo "$(date '+%F %T') submitted $s as $jid"
      else
        echo "$(date '+%F %T') sbatch for $s returned '$jid'; will retry"
      fi
    else
      status="$status $s:waiting"
    fi
  done
  echo "$(date '+%F %T')$status" > ~/e24_status.txt
  if done_exec_ds && done_exec_q7 && ! done_archive; then
    echo "$(date '+%F %T') all six cells executed; archiving"
    python scripts/e24_archive_records.py || { echo "archive FAILED; watcher stops"; echo "FAILED archive" > ~/e24_status.txt; exit 1; }
    continue
  fi
  if done_b0 && done_tx_rc && done_tx_rcp; then
    echo "$(date '+%F %T') all inputs complete; running the registered analysis"
    nice -n 10 python scripts/e24_analyze.py > ~/e24_result.txt 2>&1
    echo "$(date '+%F %T') analysis exit=$? ; output in ~/e24_result.txt and results/e24/e24_results.json"
    echo "$(date '+%F %T') E24 COMPLETE, see ~/e24_result.txt" > ~/e24_status.txt
    exit 0
  fi
  sleep 300
done
