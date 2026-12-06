# Paper figures with the system name as small-caps Drift (2026-12-05)

Copies of the figure files placed in the ATC 2027 tex folder (`figures/`, `figures/eval/`). Each was regenerated with
matplotlib 3.9.2 from its original plotting script through `tools/eval/drift_names.py` (OTTER -> \textsc{Drift},
LaTeX-rendered; Times for serif text, TeX Gyre Heros for the Arial design figures). Before renaming, every regenerated
figure was pixel-compared with the paper copy and matched (fig9b with plot_fig9 XTICK_ROT = 20, the paper version).

New figures: `eval/fig11b_chain_cancel.pdf` (Fig. 11b + the Cancel scenario, `tools/eval/plot_fig11b_merged.py`),
`eval/fig13e_frames_train.pdf` (frames after the cutover, `tools/eval/fig13e_frames.py`, from Experiment L dumps).
