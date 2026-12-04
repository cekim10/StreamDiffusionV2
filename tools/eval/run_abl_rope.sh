#!/usr/bin/env bash
# Ablation R (osdi/abl_rope/preregistration.md): Versioned Sink Reconstruction with the recorded RoPE shifts composed into one
# rotation per slot (node --rope_compose), inside the frozen Fig. 10 protocol (A -> B -> A, 1 Gbps, seed 0, S1 = 74,
# second switch at S1 + age + 44). The ordered arm is the frozen Fig. 10 Versioned runs (not re-run).
# 2 workloads x 4 ages x 3 reps = 24 runs, reps outermost, experiments expAR_<w>_a<age>.
#   elves-01:  bash tools/eval/run_abl_rope.sh first    # dog, age 60, rep 1
#   elves-01:  python tools/eval/abl_rope_report.py --first
#   elves-01:  bash tools/eval/run_abl_rope.sh rest     # the other 23 runs
#   elves-01:  python tools/eval/abl_rope_report.py
set -u
cd "$(dirname "$0")/../.."
PY=${PY:-python}
S1=74; GAP=44; AGES="10 60 150 240"
COMMON="--launch --policies precopy_replay --path A,B,A --hops 1 --allow_return --tm 1e9 --bw 1000 --migration_chunk 30 --post_chunks 500 --max_run_s 2400 --xb_horizon 100 --dyn_probe 4 --xb_policy_settings precopy_replay@thr=16:rl=1 --replay_window 12 --replay_lag 1 --replay_sink_sync --replay_retain --replay_reuse"
DOG="--video_path examples/original.mp4 --prompt_file_path examples/prompt.txt --seed 0"
BF="--video_path data/loveu_tgve_2023/butterfly-feeding-slow-motion.mp4 --prompt_file_path data/loveu_tgve_2023/butterfly-feeding-slow-motion__background.txt --seed 0"
guard() { $PY tools/eval/d0_remote.py gpu_idle --hosts A,B || { echo "[AR] hosts not on one commit or GPU 0 busy on A / B"; exit 1; }; }
one() {   # workload, age, rep
  local X; if [ "$1" = dog ]; then X="$DOG"; else X="$BF"; fi
  local M=$((S1 + $2)); local S2=$((M + GAP))
  echo "[AR] === expAR_$1_a$2 composed rep $3 (switches $S1,$S2; second trigger $M)"
  $PY tools/eval/mobility_orchestrate.py --experiment "expAR_$1_a$2" $COMMON --replay_switch_calls "$S1,$S2" --move_calls "$M" \
    --rep_start "$3" --reps 1 --node_extra="$X --rope_compose" || echo "[AR] expAR_$1_a$2 rep $3: exit $?"
}
case "${1:-}" in
  first) guard; one dog 60 1 ;;
  rest)
    guard
    for rep in 1 2 3; do for age in $AGES; do for w in dog bfly; do
      [ $rep = 1 ] && [ $age = 60 ] && [ $w = dog ] && continue
      one $w $age $rep
    done; done; done ;;
  *) echo "usage: $0 first|rest"; exit 2 ;;
esac
