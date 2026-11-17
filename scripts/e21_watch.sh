#!/bin/bash
# Waits for the E21 generation jobs, verifies the program counts, then submits the E21
# execution and the E22 smoke generation. Log: ~/e21_watch.log
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
while squeue -h -u mazaveri -o "%i" | grep -qE "^(33624|33625)$"; do sleep 300; done
echo "$(date) generation jobs finished"
ok=1
for spec in "refcoco_val:10834" "refcoco+_val:10758"; do
  pat=${spec%%:*}; want=${spec##*:}
  f=$(ls -1 outputs/runs/*m1_${pat}_DeepSeek-Coder-V2-Lite_depth_desc_greedy/programs.jsonl 2>/dev/null | tail -1)
  n=$( [ -n "$f" ] && wc -l < "$f" || echo 0 )
  echo "$pat: $f $n (want $want)"
  [ "$n" -eq "$want" ] || ok=0
done
if [ $ok -ne 1 ]; then echo "$(date) COUNT CHECK FAILED, nothing submitted"; exit 1; fi
sbatch --gres=shard:40 --job-name=hum_e21_x scripts/run_e7.sh modern configs/e21_cells.txt 0.3
sbatch --gres=shard:45 --job-name=hum_e22_smoke scripts/run_e22_gen.sh refcoco testA 20
echo "$(date) submitted"
squeue -u mazaveri
