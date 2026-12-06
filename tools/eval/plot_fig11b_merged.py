#!/usr/bin/env python3
"""Paper Fig. 14d variant: Fig. 11b final readiness for Chain (five methods) plus the Cancel scenario's Unstaged and
OTTER bars on the same axes (same frozen Fig. 11 run, same R_D metric), separated by a dashed line.
Reads osdi/fig11/fig11_results.json; style and canvas from plot_fig11.py (fonts unchanged).

Usage: python tools/eval/plot_fig11b_merged.py [--out DIR]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter

from plot_fig7_migration import HATCH, LEGEND, ROOT, WL_LABEL, WORKLOADS, annotate, configure, finish_axes
from plot_fig11 import AXES_POS, FIG_SIZE, FILL, OFF, TICK, W, XTICK_ROT, save

CHAIN = ("full", "pfull", "rfull", "base", "otter")
GAP = 0.3
YTOP = float(__import__("os").environ.get("YTOP", 400))
ROT = int(__import__("os").environ.get("ROT", 30))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    configure()
    C = json.load(open(ROOT / "results/evaluation/osdi/fig11/fig11_results.json"))["cells"]
    out = Path(a.out) if a.out else ROOT / "results/evaluation/osdi/fig11/figures"
    fig = plt.figure(figsize=FIG_SIZE)
    ax = fig.add_axes(AXES_POS)
    ax.set_yscale("log")
    meds, top = [], 0
    bars = []   # (x, scenario, method, workload)
    for i, m in enumerate(CHAIN):
        for j, w in enumerate(WORKLOADS):
            bars.append((i + (j - 0.5) * 2 * OFF, "chain", m, w))
    cx = len(CHAIN) - 1 + GAP + 1.5 * W + 0.5   # centre of the four contiguous Cancel bars
    for k, (m, w) in enumerate([(m, w) for m in ("base", "otter") for w in WORKLOADS]):
        bars.append((cx + (k - 1.5) * W, "cancel", m, w))
    for x, sc, m, w in bars:
        s = C[f"{sc}|{w}"][m]["R_D_s"]
        ax.bar(x, s["median"], width=W, color=FILL[m], hatch=HATCH[w], edgecolor="black", linewidth=1.0, zorder=3)
        ax.scatter(x + np.linspace(-0.08, 0.08, len(s["values"])), s["values"], s=12, color="black", edgecolor="white", lw=0.4, zorder=5)
        hi = max(s["values"]); top = max(top, hi); meds.append(s["median"])
        annotate(ax, x, hi * 1.25, f"{s['median']:.1f}", rotation=90, va="bottom")
    ax.set_ylim(min(meds) / 3, top * YTOP)
    ax.yaxis.set_major_locator(FixedLocator([1e1, 1e2, 1e3]))   # as Fig. 11b
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"$10^{{{int(round(np.log10(v)))}}}$"))
    ax.yaxis.set_minor_formatter(NullFormatter())
    xs = list(range(len(CHAIN))) + [cx]
    ax.axvline((len(CHAIN) - 1 + OFF + W / 2 + cx - 2 * W) / 2, color="black", lw=1.0, ls="--", zorder=1)
    ax.set_xlim(-0.55, cx + 2 * W + 0.15)
    ax.set_xticks(xs)
    ax.set_xticklabels([TICK[m] for m in CHAIN] + ["Canceled"])
    finish_axes(ax, "Final readiness (s)")
    ax.yaxis.set_label_coords(-0.145, 0.5)
    ax.tick_params(axis="x", length=0)
    plt.setp(ax.get_xticklabels(), rotation=ROT, ha="right", rotation_mode="anchor")
    hs = [Patch(fc="white", ec="black", label=WL_LABEL["dog"]), Patch(fc="white", ec="black", hatch="//", label=WL_LABEL["bfly"])]
    ax.legend(handles=hs, loc="upper left", ncol=1, frameon=False, fontsize=LEGEND, handlelength=1.2, handletextpad=0.3,
              labelspacing=0.15, borderaxespad=0.2)
    save(fig, out / "fig11b_chain_cancel")


if __name__ == "__main__":
    main()
