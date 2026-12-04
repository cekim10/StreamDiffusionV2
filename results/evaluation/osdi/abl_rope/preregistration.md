# Ablation R: ordered vs composed RoPE re-rotation in Versioned Sink Reconstruction (FROZEN 2026-12-04: DRAFT 2 approved by the user with all four ages; regression on elves-01 at c8ecf54a: test_xb ALL PASS, test_m2_live ALL PASS; nothing run before the freeze)

Purpose (paper, ATC 2027): §3.3 claims that the destination must re-apply the recorded positional shifts in the
source's original order, because a single rotation by the accumulated angle does not reproduce the same
floating-point keys. Today the evidence is an offline observation (M1/M2 follow-up, Task B: 2-6 % of bf16 key
elements differ by one ulp after a round trip). This ablation measures the end-to-end consequence inside the frozen
Fig. 10 protocol: what a byte-equivalent "algebraic" shortcut costs once the Sink digest check runs.

Labels: [V] verified in code or records, [H] hypothesis, [R] recommendation.

## 1. Facts

| fact | source | tag |
|---|---|---|
| Destination rebuild applies the owner's ordered shift list `(call, layer, row, slot, d)` one entry at a time with `_shift_temporal_rope`, then installs refreshed entries, then computes the 360 block checksums | `mobility_node.py reuse_base` | [V] code |
| A digest mismatch at the base check triggers a full Sink base resend during preparation (not on the interruption path) | `mobility_node.py` replay verify, §3.3 | [V] code |
| Fig. 10 (frozen): Versioned readiness 8.8-9.3 s at ages 10-240, full Sink 22.4-25.5 s; every delta verified, 0 fallbacks | `osdi/fig10/fig10_report.md` | [V] |
| The owner's tracker drops a slot's earlier shifts when the slot is refreshed, so shifted entries in the list are exactly the unrefreshed ones | `mobility_node.py sink_track_step` | [V] code |

## 2. Change (flag-gated, default off; frozen paths unchanged)

Node flag `--rope_compose` (ablation only): in `reuse_base`, group the shift list by (layer, row, slot), sum `d`,
and apply one `_shift_temporal_rope` per slot. Everything else (tracker, message, digest, fallback) is unchanged.
Regression before the freeze: `test_xb`, `test_m2_live`, and the Fig. 10 dry run with the flag off reproduce the old
records; dry run with the flag on.

## 3. Conditions

Fig. 10 protocol unchanged (`run_fig10.sh one`): path A -> B -> A, 1 Gbps, seed 0, S1 = 74, second switch at
S1 + age + 44. Arms: **Versioned (ordered)** = Fig. 10 frozen runs (not re-run), **Versioned (composed)** = new.
Workloads dog, bfly; ages 10, 60, 150, 240 (all Fig. 10 ages, user decision R1); 3 reps.
Runs: 2 x 4 x 3 = **24**, about 6 min each, P1 = elves-01 / 02 (`tools/eval/run_abl_rope.sh`, experiments `expAR_<w>_a<age>`;
report `tools/eval/abl_rope_report.py`).

## 4. Measures

- At the second switch's base check: number of the 360 blocks whose checksum differs from the owner's (M1), and
  whether the full-Sink fallback ran (M2).
- Second-switch readiness (s) and Sink bytes sent before the switch (M3).

## 5. Hypotheses (decided before any run)

- **R-H1** [H]: composed re-rotation fails the digest check (M1 > 0) in >= 22 of 24 valid runs.
- **R-H2** [H]: where it fails, readiness is within 15 % of the frozen full-Sink arm at the same workload and age,
  and Sink bytes are >= 90 % of a full Sink.
- **R-D1** (descriptive): M1 per workload and age. (An offline per-element ulp measure was considered and dropped
  before the freeze: the node does not keep the ordered result to compare against.)

If R-H1 is NOT supported (composition matches bit for bit in most runs), §3.3's floating-point argument is wrong for
this model and must be removed from the paper; that outcome is reported, not re-run.

## 6. Validity

Fig. 10 validity rules (one commit on all hosts, GPU 0 idle on A and B, the second switch happens, SINKOK after the
fallback). A run that fails them is re-run once and listed.

## 7. Decisions for the user

- R1: decided 2026-12-04: all four ages (24 runs).
- R2: paper placement if supported: one sentence in §5.3 ("composing the rotations fails the digest in N / 24 runs
  and falls back to a full Sink, X s readiness"), no figure.

## Amendment 1 (2026-12-04, approved by the user; after one run)

**Seen before this amendment:** the first run only (dog, age 60, rep 1): valid, 0 / 360 blocks mismatched, no
fallback, readiness 8.82 s.

**Why:** composed and ordered re-rotation can differ only for an entry shifted two or more times. The frozen Fig. 10
records, available before the freeze and not checked then, show (distinct shifted entries / shift events):
dog age 10: 0 / 0, 60: 73 / 73, 150: 73 / 219, 240: 73 / 365; bfly 10: 0 / 0, 60: 65 / 65, 150: 58 / 174,
240: 57 / 285. At ages 10 and 60 every shifted entry is shifted at most once, so the two arms are identical by
construction, and the frozen R-H1 (>= 22 of 24) could not be met whatever the floating-point behaviour. The first run
(age 60) is such a cell; no run of the hypothesis cells (ages 150, 240) has been seen.

**Changes (runs, conditions and measures unchanged; 24 runs kept):**
- **R-H1** (replaces the frozen one): composed re-rotation fails the digest check in >= 11 of the 12 valid runs at
  ages 150 and 240.
- **R-H2**: unchanged, evaluated on the failing runs at ages 150 and 240.
- **R-C1** (structural control, new): at ages 10 and 60 composed and ordered agree (0 mismatching blocks, no fallback)
  in all valid runs. A failure means the flag does not implement composition as specified, and the R-H1 runs are then
  not interpreted.
- The paper consequence in section 5 now refers to the amended R-H1.
