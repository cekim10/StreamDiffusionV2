# Experiment MB: when does proactive staging help? Mobility persistence x staging fan-out (DRAFT 1, 2026-12-04, nothing run)

SIMULATED. Purpose (paper §5.6 "When does proactive staging help?"): the frozen E9 random walk found no staging gain
(10 Gbps: readiness at the replay floor; 1 Gbps: staging traffic competes with migrations). Real users move along
corridors, roads and venues more often than uniformly. This experiment varies how persistent the movement is and how
many sites are staged, to locate where staging pays off. It is a sensitivity study of a mobility model, not a trace.

Labels: [V] verified, [H] hypothesis, [R] recommendation.

## 1. Model change (flag-gated; frozen behaviour unchanged)

- `cfg["persist"] = p`: at each move, with probability p the user keeps its previous heading if that neighbour exists,
  otherwise it moves to a uniform neighbour (the frozen rule). p = 0 draws nothing extra.
- Staging candidates are unchanged: the k sites nearest to the user (ties by site id), excluding the user's site and
  the owner. **No prediction:** in a corridor (p = 1) the next site is not necessarily among k = 1 or 2 candidates.
- Regression [V] (2026-12-04, this Mac): with p absent, base and OTTER at N 64, M 32, dwell 180, C 1 / 10, seed 0
  produce output identical to the unmodified simulator (4 / 4). Against the stored long-age sweep JSON the reported
  metrics are equal and some float averages differ in the last digit (another machine; stalled seconds identical in
  18 / 18 checked runs).

## 2. Grid (`cluster_sim.py sweep --grid mobility`, OTTER_CAL = calibration_longage.json)

N 64 on 16 sites x 8 GPUs, M 32 GB, dwell 180 s (20 moves / h), C in {1, 10} Gbps, p in {0, 0.5, 0.8, 1.0},
k in {1, 2, 4} (OTTER) plus Unstaged (once per p, C, seed), seeds 0-2: 2 x 4 x (3 + 1) x 3 = **96 runs**.

## 3. Measures

Per run: delay per move (time without local service per move), stalled s / session-h, local share, staging
GB / session-h, staged-hit rate (migrations whose base was a staged or delta version). Gain per (C, p, k) =
1 - median delay(OTTER, k) / median delay(Unstaged), medians over seeds.

## 4. Hypotheses

- **MB-H1** [H]: at 10 Gbps, |gain| < 0.10 for every (p, k): readiness stays at the replay floor whatever is staged.
- **MB-H2** [H]: at 1 Gbps, for every k, gain(p = 1.0) > gain(p = 0): persistent movement makes staging more useful.
- **MB-H3** [H, uncertain]: at 1 Gbps and p = 1.0, some k reaches gain >= 0.10.
- **MB-D1** (descriptive): gain, local share, staging GB and hit rate over the whole grid.

Reading: MB-H1 and MB-H2 supported with MB-H3 not supported means staging never pays off in this model even for
corridors at 1 Gbps; that is reported as such and §5.6 keeps its current statement.

## 5. Paper use

If informative: one small figure or table in §5.6 (gain vs p for k = 1, 2, 4 at 1 Gbps; 10 Gbps flat), labelled
simulated. Otherwise one sentence.

## 6. Decisions for the user

- MB1: the grid above (96 runs, minutes on the Mac), or add dwell 60 s (fast mobility, 192 runs)?
- MB2: the 0.10 gain threshold in MB-H1 / MB-H3.
