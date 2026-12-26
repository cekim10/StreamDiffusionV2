#!/usr/bin/env python3
"""Fig. 13e: frames after the cutover, Uninterrupted vs Drift vs without replay (P-sink), from the lossless frame dumps
of Experiment L (osdi/lpips, expFL_*). No new runs.

Rule fixed before any frame was looked at (user 2026-12-05):
  inputs   dog and train (the only non-LOVEU inputs; Fig. 13 D8: no LOVEU frames in figures), seed 0, cutover S = 74,
           the only S at which Experiment L ran P-sink; rep 1 (the only rep).
  frames   last frame of calls k = 1, 2, 4, 8, 25 after the cutover (call S - 1 + k, as fig13_strip.py / lpips_fl.py).
  PSNR     per shown frame against the uninterrupted reference frame, from the lossless (FFV1) frames.

  elves-01:  .venv/bin/python tools/eval/fig13e_frames.py extract    -> osdi/lpips/fig13e/<input>_{ref,drift,psink}_k<k>.png + psnr.json
  Mac:       python tools/eval/fig13e_frames.py plot --frames DIR      -> fig13e_frames_<input>.{pdf,png}
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/eval"))
EVAL = ROOT / "results/evaluation"
LP = EVAL / "osdi/lpips"
OUTD = LP / "fig13e"
INPUTS = ("dog", "train")
S, SEED = 74, 0
KS = (1, 2, 4, 8, 25)
METHODS = {"drift": "policy=precopy_replay*", "psink": "policy=precopy_sink*"}


def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


def extract(_a):
    import vc_frames as vf
    from PIL import Image
    OUTD.mkdir(parents=True, exist_ok=True)
    calls = [S - 1 + k for k in KS]
    res = {"rule": {"S": S, "seed": SEED, "ks": KS, "frame": "last of the call"}, "inputs": {}}
    if (OUTD / "psnr.json").exists():   # keep the other inputs' entries
        res["inputs"] = json.loads((OUTD / "psnr.json").read_text()).get("inputs", {})
    for inp in (_a.inputs.split(",") if _a.inputs else INPUTS):   # dragonD: run_fig13e_dragon.sh (2026-12-25)
        exp = EVAL / f"expFL_{inp}_s{SEED}_S{S}"
        rec, refs = {}, {}
        for m, pat in METHODS.items():
            runs = sorted(exp.glob(pat))
            assert len(runs) == 1, (inp, m, runs)
            dump = LP / "_dumps" / runs[0].name
            refs[m] = vf.read_calls(dump / "REF_B", calls)
            out = vf.read_calls(dump / "OUT_B", calls)
            rec[m] = {"run": f"{exp.name}/{runs[0].name}", "frames": {k: out[c][-1] for k, c in zip(KS, calls)}}
        same_ref = all(np.array_equal(refs["drift"][c][-1], refs["psink"][c][-1]) for c in calls)
        assert same_ref, f"{inp}: the two runs' reference frames differ"
        ref = {k: refs["drift"][c][-1] for k, c in zip(KS, calls)}
        info = {"reference_equal_across_runs": same_ref}
        for k in KS:
            Image.fromarray(ref[k]).save(OUTD / f"{inp}_ref_k{k}.png")
        for m in METHODS:
            info[m] = {"run": rec[m]["run"], "psnr": {}}
            for k in KS:
                Image.fromarray(rec[m]["frames"][k]).save(OUTD / f"{inp}_{m}_k{k}.png")
                info[m]["psnr"][k] = psnr(rec[m]["frames"][k], ref[k])
        res["inputs"][inp] = info
        print(inp, {m: {k: round(v, 1) for k, v in info[m]["psnr"].items()} for m in METHODS})
    (OUTD / "psnr.json").write_text(json.dumps(res, indent=1))


# ---- plot: layout and sizes of the motivation frame figure (make_background_figures.frames_strip, Fig. 3) ----
FIG_W = 7.7 * 7.0 / 3.33          # FIG3_SIZE width: full text width at the printed font sizes of the column figures
F_LABEL, F_TICK, F_ANNOT = 28, 28, 19
ROWS = (("Uninterrupted", "ref"), ("OTTER", "drift"), ("Without replay", "psink"))   # OTTER -> small-caps Drift via drift_names.py


# in-figure notes, as in Fig. 3 (colour set: blue #2F6DB5, orange text #B07800 / edge #E69F00); row -> (text, colour,
# columns boxed or None, x anchor in columns)
NOTES = {"train": {"drift": ("Matches the uninterrupted scene from the first call", "#2F6DB5", None, 0),
                   "psink": ("Color and lighting change (C+1 to C+4)", "#B07800", (0, 2), 0)}}
BAND = 0.42   # inches above an annotated row for its note


def plot(a):
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    from PIL import Image
    mpl.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "pdf.fonttype": 42})
    fdir = Path(a.frames)
    info = json.loads((fdir / "psnr.json").read_text())["inputs"]
    out = Path(a.out) if a.out else LP / "figures"
    out.mkdir(parents=True, exist_ok=True)
    for inp in (a.inputs.split(",") if a.inputs else INPUTS):
        notes = NOTES.get(inp, {}) if a.notes else {}
        n = len(KS)
        top, bottom, gap = 0.48, 0.10, 0.07
        left_pad, label_w, right_pad = 0.03, 2.66, 0.03
        x0 = left_pad + label_w
        fw = (FIG_W - x0 - right_pad - (n - 1) * gap) / n
        fh = fw * 0.42   # tiles cropped top/bottom (centred) to this aspect, never stretched (as Fig. 3)
        gaps = [0.0] + [gap + (BAND if key in notes else 0.0) for _, key in ROWS[1:]]
        H = top + len(ROWS) * fh + sum(gaps) + bottom
        fig = plt.figure(figsize=(FIG_W, H))
        y = H - top
        for r, (label, key) in enumerate(ROWS):
            y -= gaps[r] + fh
            for c, k in enumerate(KS):
                im = np.asarray(Image.open(fdir / f"{inp}_{key}_k{k}.png"))
                Hf, Wf = im.shape[:2]
                keep = min(Hf, int(round(Wf * fh / fw)))
                r0 = (Hf - keep) // 2
                ax = fig.add_axes([(x0 + c * (fw + gap)) / FIG_W, y / H, fw / FIG_W, fh / H])
                ax.imshow(im[r0:r0 + keep], aspect="auto"); ax.set_xticks([]); ax.set_yticks([])
                for sp in ax.spines.values():
                    sp.set_visible(False)
                if r == 0:
                    ax.text(0.5, 1.04, f"C+{k}", transform=ax.transAxes, ha="center", va="bottom", fontsize=F_TICK)
                if key != "ref":
                    v = info[inp][key]["psnr"][str(k)]
                    ax.text(0.04, 0.05, f"{v:.0f} dB", transform=ax.transAxes, ha="left", va="bottom", fontsize=F_ANNOT,
                            family="DejaVu Sans", style="italic", weight="bold", color="black",
                            bbox=dict(boxstyle="round,pad=0.18", fc="white", alpha=0.85, ec="none"))
                if c == 0:
                    fig.text((x0 - 0.12) / FIG_W, (y + fh / 2) / H, label, ha="right", va="center", fontsize=F_LABEL,
                             weight="bold" if key == "drift" else "normal")   # the system's row in bold (user 2026-12-05)
            if key in notes:
                text, col, box, cx = notes[key]
                fig.text((x0 + cx * (fw + gap) + 0.02) / FIG_W, (y + fh + 0.08) / H, text, ha="left", va="bottom",
                         fontsize=F_ANNOT, family="DejaVu Sans", style="italic", weight="bold", color=col)
                if box is not None:
                    bx0 = x0 + box[0] * (fw + gap) - 0.03
                    bx1 = x0 + box[1] * (fw + gap) + fw + 0.03
                    fig.add_artist(Rectangle((bx0 / FIG_W, (y - 0.03) / H), (bx1 - bx0) / FIG_W, (fh + 0.06) / H,
                                             transform=fig.transFigure, fill=False, ec="#E69F00", lw=3.0))
        name = out / f"fig13e_frames_{inp}"
        fig.savefig(name.with_suffix(".png"), dpi=300)
        fig.savefig(name.with_suffix(".pdf"))
        plt.close(fig)
        print(f"  {name}.{{pdf,png}}")


# ---- one column (user 2026-12-25): the layout, tile aspect and printed font sizes of the motivation frame figure
# (plot_state_loss_frames_cat_col.py, Fig. 4) so the two read as one family; Drift colorset annotations:
# blue (#0070C0, replay / recent KV) on the Drift row, red (#CC0000, issue) on the without-replay row.
NOTES_COL = {"dragonD": {"drift": ("Matches the uninterrupted frames", "#0070C0", None),
                         "psink": ("Head and pose change (C+1 to C+4)", "#CC0000", (0, 2))}}


def plot_col(a):
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    from PIL import Image
    sys.path.insert(0, str(ROOT / "tools"))
    import make_background_figures as bf
    bf.configure_matplotlib()
    W, TILE_AR, TOP, GAP, BAND, BOTTOM = 12.15, 2.0, 0.46, 0.07, 0.40, 0.08
    LEFT_PAD, LABEL_W, RIGHT_PAD = 0.03, 2.66, 0.03
    fdir = Path(a.frames)
    info = json.loads((fdir / "psnr.json").read_text())["inputs"]
    out = Path(a.out) if a.out else LP / "figures"
    for inp in (a.inputs.split(",") if a.inputs else INPUTS):
        notes = NOTES_COL.get(inp, {})
        n = len(KS)
        x0 = LEFT_PAD + LABEL_W
        fw = (W - x0 - RIGHT_PAD - (n - 1) * GAP) / n
        fh = fw / TILE_AR
        gaps = [0.0] + [GAP + (BAND if key in notes else 0.0) for _, key in ROWS[1:]]
        H = TOP + len(ROWS) * fh + sum(gaps) + BOTTOM
        fig = plt.figure(figsize=(W, H))
        y = H - TOP
        for r, (label, key) in enumerate(ROWS):
            y -= gaps[r] + fh
            for c, k in enumerate(KS):
                im = np.asarray(Image.open(fdir / f"{inp}_{key}_k{k}.png"))
                Hf, Wf = im.shape[:2]
                keep = min(Hf, int(round(Wf / TILE_AR)))
                r0 = (Hf - keep) // 2
                ax = fig.add_axes([(x0 + c * (fw + GAP)) / W, y / H, fw / W, fh / H])
                ax.imshow(im[r0:r0 + keep], aspect="auto"); ax.set_xticks([]); ax.set_yticks([])
                for sp in ax.spines.values():
                    sp.set_visible(False)
                if r == 0:
                    ax.text(0.5, 1.04, f"C+{k}", transform=ax.transAxes, ha="center", va="bottom", fontsize=bf.F2_TICK)
                if key != "ref":
                    bf._in_label(ax, 0.04, 0.05, f"{info[inp][key]['psnr'][str(k)]:.0f} dB", bf.F2_ANNOT, transform=ax.transAxes,
                                 ha="left", va="bottom", color=bf.PS_INK, weight="bold",
                                 bbox=dict(boxstyle="round,pad=0.18", fc="white", alpha=0.85, ec="none"))
                if c == 0:
                    fig.text((x0 - 0.12) / W, (y + fh / 2) / H, label, ha="right", va="center", fontsize=bf.F2_LABEL,
                             weight="bold" if key == "drift" else "normal", linespacing=1.0)
            if key in notes:
                text, col, box = notes[key]
                fig.text((x0 + 0.02) / W, (y + fh + BAND / 2 - 0.02) / H, text, ha="left", va="center", fontsize=bf.F2_ANNOT,
                         family=bf.CAKE_SANS, style="italic", weight="bold", color=col)
                if box is not None:
                    bx0 = x0 + box[0] * (fw + GAP) - 0.03
                    bx1 = x0 + box[1] * (fw + GAP) + fw + 0.03
                    fig.add_artist(Rectangle((bx0 / W, (y - 0.03) / H), (bx1 - bx0) / W, (fh + 0.06) / H,
                                             transform=fig.transFigure, fill=False, ec=col, lw=3.0))
        bf.save(fig, out / f"fig13e_frames_{inp}_col", tight=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["extract", "plot", "plotcol"])
    ap.add_argument("--frames", default=str(OUTD))
    ap.add_argument("--out", default=None)
    ap.add_argument("--inputs", default=None, help="comma list (default: both)")
    ap.add_argument("--notes", action="store_true", help="in-figure notes (NOTES)")
    a = ap.parse_args()
    {"extract": extract, "plot": plot, "plotcol": plot_col}[a.mode](a)


if __name__ == "__main__":
    main()
