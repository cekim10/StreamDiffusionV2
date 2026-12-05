# Experiment CO: does a Drift migration slow other sessions on the source and destination hosts? (FROZEN 2026-12-05: user "할수있으면 하자" to the proposal; written and frozen before any run)

Purpose (paper, ATC 2027, reviewer risk "testbed realism"): every Drift testbed run so far has one session per host. A
destination replays 12 calls and receives the Sink while the source pre-copies and logs; on a multi-GPU edge server
other sessions run on the other GPUs and share the host (PCIe, CPU, host memory, NIC). This experiment measures whether
a migration slows such a co-located session, and whether co-location changes the migration itself.

Labels: [V] verified, [H] hypothesis.

## 1. Facts

| fact | source | tag |
|---|---|---|
| One session per GPU: the simulator places each session on its own GPU (16 sites x 8 GPUs); Drift replays on the GPU reserved for the incoming session | `cluster_sim.py`, §5.6 | [V] |
| Same-GPU overhead of sending migration state: source slowed 1.6-2.0 %, staging 0.9-1.7 % | Fig. 14a | [V] |
| Concurrency pilot C3a (two simultaneous migrations on the same hosts, own GPUs, n = 1): served calls/s 1.42-1.44 vs 1.43 alone; gap +0.00-0.08 s | `osdi/concurrency/pilot_protocol.md` §10 | [V] |
| XB validity checks GPU 0 idle only; a GPU-1 process does not change validity | `xb_validity.py` | [V] code |

Same-GPU sharing (two sessions time-sliced on one GPU) is outside Drift's deployment model and is not tested.

## 2. Conditions

- Session S1: Drift (frozen Fig. 7 configuration, `run_fig7.sh` COMMON + OTTER flags), A = elves-01 GPU 0 -> B = elves-02
  GPU 0, 1 Gbps, trigger at call 30. Workloads dog, bfly; 5 reps each = **10 runs** (`expCO_<w>`).
- Bystanders: upstream StreamDiffusionV2 (unmodified loop, as Fig. 8b / 14a; dog looped x60, seed 0) on GPU 1 of A and
  of B, started before S1 and running until S1 ends; each call's wall-clock end is logged
  (`tools/eval/colo_bystander.py`). S1 starts only after both bystanders have logged 40 calls.
- Bystander alone: both bystanders without S1, 220 calls, **3 runs**.
- Order: first run (dog rep 1) checked with `colo_report.py --first`; then 3 alone runs, then reps interleaved
  (`tools/eval/run_colo.sh`). About 1.5 h. elves-03 / 04 are not used.

## 3. Measures

Bystander inter-call interval by window (call end time): W0 = 30 s before the migration starts (Sink snapshot pause),
Wm = migration start -> B's first output, Wr = B's replay (replay base -> resume), Wp = 30 s after B's first output.
S1: Fig. 7 metrics (delivery gap, TTFO-local, bytes).

## 4. Hypotheses (decided before any run)

- **CO-H1** [H]: destination host: for each workload, the median over valid runs of median(Wm) / median(W0) of the B:1
  bystander is <= 1.05.
- **CO-H2** [H]: source host: the same for the A:1 bystander.
- **CO-H3** [H]: for each workload, S1's median delivery gap and TTFO-local are within 10 % of the frozen Fig. 7 Drift medians.
- **CO-D1** (descriptive): Wr / W0, Wp / W0, P95 ratios, largest Wm interval, W0 vs bystander alone.

## 5. Validity

Fig. 7 validity for S1 (`fig7_report.run_record`). Bystander: process alive until stopped, stamps cover W0..Wp,
>= 10 intervals in W0 and >= 5 in Wm. GPU 0 and GPU 1 idle on A and B before each run, one commit on all hosts. An
invalid run is re-run once and listed.

## Note 1 (2026-12-05, after the first run; hypotheses, measures and rules unchanged)

The first run (dog rep 1) is invalid by section 5: both bystanders finished their looped input (1,022 calls, ~9 min)
458 s before S1's trigger, because the orchestrator needs ~970 s from its start to the trigger (node launch and
reference generation). No bystander interval overlaps any window, so nothing about CO-H1/H2 was seen. Procedure change:
the orchestrator starts first and the bystanders start 690 s later (trigger ~280 s into their ~600 s run); the GPU
check now asserts that each bystander's own pid is on GPU 1 and not on GPU 0 (S1 is on GPU 0 by then). The invalid run
is moved to `expCO_dog_invalid_note1` and dog rep 1 is re-run.

## 6. Paper use

If supported: one or two sentences in §5.7 ("a migration slows a co-located session on the source / destination host by
at most X %"). If not: recorded, not in the paper, and the paper makes no claim of interference-free co-location.
