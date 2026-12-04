# Experiment L: perceptual fidelity (LPIPS) after a verified cutover (FROZEN 2026-12-04: DRAFT 1 approved by the user with L1 = subset, L2 = 0.10; nothing run)

Purpose (paper, ATC 2027): the fidelity evidence today is PSNR (Fig. 13, Table 2) and the reference-relative temporal
PSNR (tPSNR, already measured in Fig. 13: F_T = 0.613), plus the Fig. 13d frame strips. Reviewers ask for a
perceptual metric. This experiment adds LPIPS on a fixed subset of the Fig. 13 conditions, with replay and without
(P-sink), so the replay benefit is shown in a perceptual metric too.

Labels: [V] verified in code or records, [H] hypothesis, [R] recommendation.

## 1. Facts

| fact | source | tag |
|---|---|---|
| A run with the same input, seed and switch call is deterministic; strip re-runs reproduced their sweep runs exactly (4 / 4) | Fig. 13, `strip_check.json` (c8ecf54a) | [V] |
| `--dump_frames DIR --dump_calls N` writes the destination's output after its switch and the same-seed reference frames over the same span, lossless (FFV1) | `strip_protocol.md`, `mobility_node.py` | [V] |
| Four dumped runs take 1.2 GB on elves-01 | `_dumps/` | [V] |
| Fig. 13 sweep: OTTER first call median 30.8 dB vs P-sink 16.0 dB at S = 74; W3 43.2 vs 43.4 dB | `fig13_results.md` | [V] |

## 2. Conditions (fixed before any run)

- **Inputs:** all ten Fig. 13 inputs.
- **OTTER:** seed 0, S in {70, 74, 78} (spread over the Fig. 13 range, every second S of the seed-0 set skipped
  uniformly, not by result): 30 runs, each the Fig. 13 sweep command plus `--dump_frames
  results/evaluation/osdi/lpips/_dumps --dump_calls 160`.
- **P-sink:** seed 0, S = 74 (the Fig. 13 D10 condition): 10 runs.
- **Runs: 40**, about 6 min each (about 4 h), on P1 = elves-01 / 02 with A = elves-02, B = elves-01 (as the strips).
- **Validity:** each run must equal its Fig. 13 sweep run (`fig13_report.same_series`); a run that does not is
  reported and excluded (the sweep's PSNR stands).

## 3. Measures

- LPIPS (AlexNet backbone, `lpips` package, inputs scaled to [-1, 1]) between the destination's frame and the
  reference frame, every frame of calls k = 1-100 after the cutover; per call the median over its frames; windows
  W1 = k 1-8, W2 = 9-24, W3 = 25-100 and the first call, as in Fig. 13.
- Computed offline on elves-01 in a separate venv (`~/venv-plot` plus `lpips`), never in the experiment venv.

## 4. Hypotheses

- **L-H1** [H]: at S = 74, the first-call LPIPS of OTTER is lower (better) than P-sink's in >= 8 of 10 inputs
  (perceptual counterpart of F13-H4).
- **L-H2** [H]: over the 30 OTTER runs, the median W3 LPIPS is <= 0.10.
- **L-D1** (descriptive): per input, first-call / W1 / W3 LPIPS; Spearman rho between W3 LPIPS and W3 PSNR over the
  30 runs.

L-H2's threshold is a judgement: LPIPS 0.1 is commonly read as "minor perceptual difference"; if the user prefers a
different threshold it must be set before any run.

## 4b. Tools

`tools/eval/run_lpips.sh first` (dog OTTER S 74 and dog P-sink, both dump paths checked) then `rest` (38 runs);
`tools/eval/lpips_fl.py check` (equality with the sweep) and `compute` (LPIPS, verdicts) in `~/venv-plot` with
`lpips` installed. Regression: no harness code changes (dumps exist since Fig. 13d).

## 5. Paper use

One column in Table 2 (W3 LPIPS per input) and one sentence in §5.2 (first-call LPIPS with vs without replay). No new
figure.

## 6. Decisions for the user

- L1: decided 2026-12-04: the subset (40 runs).
- L2: decided 2026-12-04: 0.10.
