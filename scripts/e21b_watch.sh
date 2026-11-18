#!/bin/bash
# Waits for the E21 RefCOCO val re-run (33653), runs the E21 analysis into ~/e21_result.txt,
# then submits the E22 test generation for RefCOCO val in the freed slot.
cd /home/mazaveri/hpc-prog/humayun/Dessertation/spec-guard
while squeue -h -u mazaveri -o "%i" | grep -qx 33653; do sleep 300; done
echo "$(date) 33653 finished" > ~/e21_result.txt
tail -n 3 outputs/slurm/hum_e21_x2_33653.out >> ~/e21_result.txt
python scripts/e21_analyze.py >> ~/e21_result.txt 2>&1
echo "InvalidPatch records:" >> ~/e21_result.txt
grep -c InvalidPatch outputs/runs/*e7_modern_e21_c5_ds_refcoco_val/records.jsonl >> ~/e21_result.txt 2>&1
sbatch --gres=shard:45 --job-name=hum_e22_g_rc scripts/run_e22_gen.sh refcoco val >> ~/e21_result.txt 2>&1
echo "$(date) done" >> ~/e21_result.txt
