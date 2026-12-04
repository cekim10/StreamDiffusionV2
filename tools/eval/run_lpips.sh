#!/usr/bin/env bash
# Experiment L (osdi/lpips/preregistration.md): the Fig. 13 sweep commands for 10 inputs, seed 0, OTTER at S 70 / 74 / 78
# and P-sink at S 74, roles swapped (A = elves-02, B = elves-01) with frame dumps on B. 40 runs, experiments
# expFL_<input>_s0_S<S>. Each run must equal its Fig. 13 sweep run (lpips_fl.py check).
#   elves-01:  bash tools/eval/run_lpips.sh first     # dog OTTER S 74 and dog P-sink (checks both dump paths)
#   elves-01:  python tools/eval/lpips_fl.py check
#   elves-01:  bash tools/eval/run_lpips.sh rest      # the other 38
#   elves-01:  python tools/eval/lpips_fl.py check && ~/venv-plot/bin/python tools/eval/lpips_fl.py compute
set -u
cd "$(dirname "$0")/../.."
PY=${PY:-python}
L=data/loveu_tgve_2023
inp() {
  case $1 in
    dog) echo "examples/original.mp4 examples/prompt.txt" ;;
    bird) echo "examples/bird.mp4 examples/bird_prompt.txt" ;;
    boxing) echo "examples/boxing.mp4 examples/boxing_prompt.txt" ;;
    train) echo "examples/train.mp4 examples/train_prompt.txt" ;;
    basketball) echo "$L/basketball-shot.mp4 $L/basketball-shot__object.txt" ;;
    hockey) echo "$L/ice-hockey.mp4 $L/ice-hockey__background.txt" ;;
    swimmer) echo "$L/swimmer.mp4 $L/swimmer__style.txt" ;;
    audi) echo "$L/audi-snow-trail.mp4 $L/audi-snow-trail__multiple.txt" ;;
    circus) echo "$L/circus-ball-act.mp4 $L/circus-ball-act__background.txt" ;;
    bfly) echo "$L/butterfly-feeding-slow-motion.mp4 $L/butterfly-feeding-slow-motion__background.txt" ;;
    *) echo "unknown input $1" >&2; exit 2 ;;
  esac
}
INPUTS="dog bird boxing basketball hockey swimmer train audi circus bfly"
SETV="precopy_sink@thr=256:rl=10;precopy_replay@thr=16:rl=1"
COMMON="--launch --hops 1 --tm 1e9 --bw 1000 --migration_chunk 30 --post_chunks 160 --max_run_s 2400 --xb_horizon 101 --horizon_calls 130 --dyn_probe 4 --xb_policy_settings $SETV"
OTTER="--replay_window 12 --replay_lag 1 --replay_sink_sync --replay_retain --replay_reuse"
NODES="--nodes A=elves-02.be.ucsc.edu,B=elves-01.be.ucsc.edu --agent_hosts A=elves-02.be.ucsc.edu,B=elves-01.be.ucsc.edu"
DUMP="--dump_frames results/evaluation/osdi/lpips/_dumps --dump_calls 160"
guard() { $PY tools/eval/d0_remote.py gpu_idle --hosts A,B || { echo "[FL] hosts not on one commit or GPU 0 busy"; exit 1; }; }
nodex() { set -- $(inp "$1"); echo "--video_path $1 --prompt_file_path $2 --seed 0 --block_ck --fidelity_log"; }
otter() {   # input, S
  echo "[FL] === OTTER $1 S $2"
  $PY tools/eval/mobility_orchestrate.py --experiment "expFL_$1_s0_S$2" $COMMON $NODES $OTTER --policies precopy_replay \
    --replay_switch_calls "$2" --rep_start 1 --reps 1 $DUMP --node_extra="$(nodex "$1")" || echo "[FL] OTTER $1 S$2: exit $?"
}
psink() {   # input
  echo "[FL] === P-sink $1 S 74"
  $PY tools/eval/mobility_orchestrate.py --experiment "expFL_$1_s0_S74" $COMMON $NODES --policies precopy_sink \
    --sink_switch_calls 74 --rep_start 1 --reps 1 $DUMP --node_extra="$(nodex "$1")" || echo "[FL] P-sink $1: exit $?"
}
case "${1:-}" in
  first) guard; otter dog 74; psink dog ;;
  rest)
    guard
    for x in $INPUTS; do
      for S in 70 74 78; do [ "$x" = dog ] && [ $S = 74 ] && continue; otter $x $S; done
      [ "$x" = dog ] || psink $x
    done ;;
  *) echo "usage: $0 first|rest"; exit 2 ;;
esac
