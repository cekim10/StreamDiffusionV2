#!/usr/bin/env bash
# Experiment CO (osdi/colo/preregistration.md): Drift migration A (elves-01:0) -> B (elves-02:0) in the frozen Fig. 7
# configuration (1 Gbps, call 30), while a bystander StreamDiffusionV2 session runs on GPU 1 of both hosts
# (tools/eval/colo_bystander.py). Experiments expCO_<w>; bystander stamps osdi/colo/bystander/<tag>_{A,B}.jsonl.
#   elves-01:  bash tools/eval/run_colo.sh first     # dog rep 1
#   elves-01:  python tools/eval/colo_report.py --first
#   elves-01:  bash tools/eval/run_colo.sh rest      # 3 bystander-alone runs + the other 9 Drift runs
#   elves-01:  python tools/eval/colo_report.py
set -u
cd "$(dirname "$0")/../.."
PY=${PY:-python}
SETV="precopy_full@thr=256:rl=10;recompute_full@lag=1:rl=1;precopy_replay@thr=16:rl=1"
COMMON="--hops 1 --tm 1e9 --bw 1000 --migration_chunk 30 --post_chunks 1500 --max_run_s 2400 --xb_horizon 100 --horizon_calls 130 --dyn_probe 4"
OTTER="--replay_window 12 --replay_lag 1 --replay_sink_sync --replay_retain --replay_reuse"
DOG="--video_path examples/original.mp4 --prompt_file_path examples/prompt.txt --seed 0"
BF="--video_path data/loveu_tgve_2023/butterfly-feeding-slow-motion.mp4 --prompt_file_path data/loveu_tgve_2023/butterfly-feeding-slow-motion__background.txt --seed 0"
BY="$PY tools/eval/colo_bystander.py ctl"
LEAD=${LEAD:-690}
guard() {   # retries for 60 s: a just-killed bystander may still hold its GPU memory for a few seconds
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do $PY tools/eval/d0_remote.py gpu_idle --hosts A:0,A:1,B:0,B:1 && return 0; sleep 5; done
  echo "[CO] hosts not on one commit or a GPU busy on A / B"; exit 1; }
one() {   # workload, rep
  local X; if [ "$1" = dog ]; then X="$DOG"; else X="$BF"; fi
  local T="co_$1_rep$2"
  guard
  # Note 1: the orchestrator reaches the trigger ~970 s after it starts (node launch + reference) and a bystander lives
  # ~600 s, so the bystanders start LEAD s after the orchestrator (trigger ~280 s into their run).
  echo "[CO] === expCO_$1 Drift rep $2 (bystanders on A:1, B:1 from +${LEAD}s)"
  $PY tools/eval/mobility_orchestrate.py --experiment "expCO_$1" --launch $COMMON --xb_policy_settings "$SETV" $OTTER --policies precopy_replay \
    --rep_start "$2" --reps 1 --node_extra="$X" & local po=$!
  sleep "$LEAD"
  $BY start --tag "$T" && $BY wait --tag "$T" || echo "[CO] $T: bystanders failed to start (run invalid)"
  wait $po || echo "[CO] expCO_$1 rep $2: exit $?"
  $BY stop --tag "$T"; $BY fetch --tag "$T"
}
alone() {   # rep: bystanders only, 220 calls
  local T="co_alone_rep$1"
  [ -f "results/evaluation/osdi/colo/bystander/${T}_B.jsonl" ] && { echo "[CO] $T exists, skipped"; return; }
  guard
  $BY start --tag "$T" && $BY wait --tag "$T" --min_calls 220 --timeout 1200
  $BY stop --tag "$T"; $BY fetch --tag "$T"
}
case "${1:-}" in
  first) one dog 1 ;;
  rest)
    for r in 1 2 3; do alone $r; done
    one bfly 1
    for r in 2 3 4 5; do one dog $r; one bfly $r; done ;;
  *) echo "usage: $0 first|rest"; exit 2 ;;
esac
