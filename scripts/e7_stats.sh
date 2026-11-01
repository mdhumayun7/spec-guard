#!/bin/bash
# E7 paired statistics from archived records. Within-stack B0 vs C5, and the
# legacy-to-modern delta on identical programs.
set -u
PY=/home/mazaveri/.conda/envs/specguard/bin/python
OUT=results/phase2a_e7/stats; mkdir -p "$OUT"
rec () { ls -d outputs/runs/*e7_$1_$2/records.jsonl 2>/dev/null | tail -1; }

run () {  # run <file> <A> <B> <labelA> <labelB>
  local f=$1 a=$2 b=$3 la=$4 lb=$5
  [ -f "$a" ] && [ -f "$b" ] || { echo "SKIP $f (missing records)"; return; }
  [ -f "$OUT/$f.json" ] && { echo "HAVE $f"; return; }
  echo ""; echo "### $f"
  $PY eval/paired_stats.py --a "$a" --b "$b" --label-a "$la" --label-b "$lb" \
      --cluster --out "$OUT/$f.json" | grep -E "^all|cluster CI|gates|index join"
}

for DSU in refcoco refcocop; do
  for G in ds q7; do
    run "modern_b0_vs_c5${G}_${DSU}"  "$(rec modern b0_$DSU)" "$(rec modern c5_${G}_$DSU)" "modern B0" "modern C5 $G"
    run "legacy_b0_vs_c5${G}_${DSU}"  "$(rec legacy b0_$DSU)" "$(rec legacy c5_${G}_$DSU)" "legacy B0" "legacy C5 $G"
  done
  for C in b0 c5_ds c5_q7 c2_q7; do
    run "stack_delta_${C}_${DSU}" "$(rec legacy ${C}_$DSU)" "$(rec modern ${C}_$DSU)" "legacy" "modern"
  done
done

# RefCOCOg (9602, longest expressions): Hypothesis 3
for G in ds q7; do
  run "modern_b0_vs_c5${G}_refcocog" "$(rec modern b0_refcocog)" "$(rec modern c5_${G}_refcocog)" "modern B0" "modern C5 $G"
  run "legacy_b0_vs_c5${G}_refcocog" "$(rec legacy b0_refcocog)" "$(rec legacy c5_${G}_refcocog)" "legacy B0" "legacy C5 $G"
done
for C in b0 c5_ds c5_q7 c2_ds c2_q7 c4_ds; do
  run "stack_delta_${C}_refcocog" "$(rec legacy ${C}_refcocog)" "$(rec modern ${C}_refcocog)" "legacy" "modern"
done

# RefCOCOg (9602, longest expressions): Hypothesis 3
for G in ds q7; do
  run "modern_b0_vs_c5${G}_refcocog" "$(rec modern b0_refcocog)" "$(rec modern c5_${G}_refcocog)" "modern B0" "modern C5 $G"
  run "legacy_b0_vs_c5${G}_refcocog" "$(rec legacy b0_refcocog)" "$(rec legacy c5_${G}_refcocog)" "legacy B0" "legacy C5 $G"
done
for C in b0 c5_ds c5_q7 c2_ds c2_q7 c4_ds; do
  run "stack_delta_${C}_refcocog" "$(rec legacy ${C}_refcocog)" "$(rec modern ${C}_refcocog)" "legacy" "modern"
done

# Remaining cells: C3, C4 Qwen RefCOCOg, Yi
for C in c3_q7 c3_ds; do
  for DSU in refcoco refcocop; do
    run "stack_delta_${C}_${DSU}" "$(rec legacy ${C}_${DSU})" "$(rec modern ${C}_${DSU})" "legacy" "modern"
  done
done
run "stack_delta_c4_q7_refcocog" "$(rec legacy c4_q7_refcocog)" "$(rec modern c4_q7_refcocog)" "legacy" "modern"
for C in c1_yi c2_yi c5_yi; do
  run "stack_delta_${C}_refcoco" "$(rec legacy ${C}_refcoco)" "$(rec modern ${C}_refcoco)" "legacy" "modern"
done
# Yi against B0, both stacks
run "modern_b0_vs_c5yi_refcoco" "$(rec modern b0_refcoco)" "$(rec modern c5_yi_refcoco)" "modern B0" "modern C5 Yi"
run "legacy_b0_vs_c5yi_refcoco" "$(rec legacy b0_refcoco)" "$(rec legacy c5_yi_refcoco)" "legacy B0" "legacy C5 Yi"

# Deltas missed by the first loop: C4 on testA, C2 DeepSeek on testA
for DSU in refcoco refcocop; do
  for C in c4_q7 c4_ds c2_ds; do
    run "stack_delta_${C}_${DSU}" "$(rec legacy ${C}_${DSU})" "$(rec modern ${C}_${DSU})" "legacy" "modern"
  done
done
