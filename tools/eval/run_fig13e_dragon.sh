#!/usr/bin/env bash
# Fig. 13e frames on the dragon input of the motivation figure (user 2026-12-25): the Fig. 4 run's input and prompt
# (examples/original.mp4 + examples/dragon_d_prompt.txt, seed 0) under the Experiment L conditions (run_lpips.sh):
# Drift (precopy_replay) and without replay (P-sink, precopy_sink), both at S = 74, rep 1, frame dumps on B.
# Two runs (about 6 min each), experiment expFL_dragonD_s0_S74. Illustrative only: no hypothesis, not in Table 2.
#   elves-01:  bash tools/eval/run_fig13e_dragon.sh
#   elves-01:  python tools/eval/fig13e_frames.py extract --inputs dragonD
#   Mac:       python3.11 tools/eval/fig13e_frames.py plot --inputs dragonD --frames DIR
set -u
cd "$(dirname "$0")/../.."
PY=${PY:-python}
SETV="precopy_sink@thr=256:rl=10;precopy_replay@thr=16:rl=1"
COMMON="--launch --hops 1 --tm 1e9 --bw 1000 --migration_chunk 30 --post_chunks 160 --max_run_s 2400 --xb_horizon 101 --horizon_calls 130 --dyn_probe 4 --xb_policy_settings $SETV"
OTTER="--replay_window 12 --replay_lag 1 --replay_sink_sync --replay_retain --replay_reuse"
NODES="--nodes A=elves-02.be.ucsc.edu,B=elves-01.be.ucsc.edu --agent_hosts A=elves-02.be.ucsc.edu,B=elves-01.be.ucsc.edu"
DUMP="--dump_frames results/evaluation/osdi/lpips/_dumps --dump_calls 160"
NX="--video_path examples/original.mp4 --prompt_file_path examples/dragon_d_prompt.txt --seed 0 --block_ck --fidelity_log"
EXP=expFL_dragonD_s0_S74
# guard: GPU 0 idle here (B = elves-01); A = elves-02 checked by hand before launch. d0_remote gpu_idle needs all four agents.
n=$(nvidia-smi -i 0 --query-compute-apps=pid --format=csv,noheader | wc -l); [ "$n" = 0 ] || { echo "[13e] GPU 0 busy here"; exit 1; }
echo "[13e] === Drift S 74"
$PY tools/eval/mobility_orchestrate.py --experiment $EXP $COMMON $NODES $OTTER --policies precopy_replay \
  --replay_switch_calls 74 --rep_start 1 --reps 1 $DUMP --node_extra="$NX" || echo "[13e] Drift: exit $?"
echo "[13e] === P-sink S 74"
$PY tools/eval/mobility_orchestrate.py --experiment $EXP $COMMON $NODES --policies precopy_sink \
  --sink_switch_calls 74 --rep_start 1 --reps 1 $DUMP --node_extra="$NX" || echo "[13e] P-sink: exit $?"
