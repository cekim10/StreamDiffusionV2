#!/usr/bin/env python3
"""Run a plotting script with the system name shown as small-caps Drift (paper: \\newcommand{\\sys}{\\textsc{Drift}}).

Every Text in a figure whose string contains "OTTER" is rewritten just before savefig: "OTTER" -> \\textsc{Drift}, and
that one Text is rendered with LaTeX (newtxtext = Times, matching the figures' Times New Roman). Sizes, positions and
all other text are unchanged; the plotting scripts themselves are not edited.

    python tools/eval/drift_names.py tools/eval/plot_fig11.py [script args ...]
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

import matplotlib

# Times (newtxtext) for serif text; TeX Gyre Heros (Helvetica / Arial metrics) for sans text, both with real small caps
matplotlib.rcParams["text.latex.preamble"] = r"\usepackage[T1]{fontenc}\usepackage{newtxtext}"
import matplotlib.figure  # noqa: E402
import matplotlib.text  # noqa: E402

OLD = "OTTER"
NEW = r"\textsc{Drift}"
_TEX_SPECIAL = {"%": r"\%", "&": r"\&", "#": r"\#", "_": r"\_"}


SANS = ("arial", "helvetica", "dejavu sans", "sans")


def _tex(s: str, t=None) -> str:
    out = s
    for k, v in _TEX_SPECIAL.items():
        out = out.replace(k, v)
    out = out.replace(OLD, NEW)
    if t is not None:   # usetex ignores the Text's own family / weight / style: carry them into the LaTeX string
        name = t.get_fontname().lower()
        pre = (r"\fontfamily{qhv}\selectfont" if any(k in name for k in SANS) else r"\rmfamily")
        w = t.get_fontweight()
        if w == "bold" or (isinstance(w, (int, float)) and w >= 600):
            pre += r"\bfseries"
        if t.get_fontstyle() in ("italic", "oblique"):
            pre += r"\itshape"
        out = "{" + pre + " " + out + "}"
    return out


def rename(fig) -> int:
    from matplotlib.ticker import FixedFormatter
    n = 0
    fig.canvas.draw()   # materialise tick labels; tick text comes from the formatter at every draw
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            for which, ticks in (("major", axis.get_major_ticks()), ("minor", axis.get_minor_ticks())):
                labs = [t.label1.get_text() for t in ticks]
                if not any(OLD in s for s in labs):
                    continue
                lab0 = next(tk.label1 for tk in ticks if OLD in tk.label1.get_text())
                fmt = FixedFormatter([_tex(s, lab0) if OLD in s else s for s in labs])
                (axis.set_major_formatter if which == "major" else axis.set_minor_formatter)(fmt)
                for t in ticks:
                    if OLD in t.label1.get_text():
                        for lab in (t.label1, t.label2):
                            lab.set_usetex(True)
                        n += 1
    for t in fig.findobj(matplotlib.text.Text):
        s = t.get_text()
        if OLD in s and "$" not in s:
            t.set_text(_tex(s, t))
            t.set_usetex(True)
            n += 1
    return n


_orig_savefig = matplotlib.figure.Figure.savefig


def _savefig(self, *a, **kw):
    import os
    if os.environ.get("DRIFT_RENAME", "1") != "0":
        rename(self)
    out = os.environ.get("DRIFT_OUT")   # optional: write into this directory instead (basename kept)
    if out and a and isinstance(a[0], (str, os.PathLike)):
        Path(out).mkdir(parents=True, exist_ok=True)
        a = (str(Path(out) / Path(a[0]).name), *a[1:])
    return _orig_savefig(self, *a, **kw)


matplotlib.figure.Figure.savefig = _savefig

if __name__ == "__main__":
    script = Path(sys.argv[1]).resolve()
    sys.argv = [str(script), *sys.argv[2:]]
    sys.path.insert(0, str(script.parent))
    runpy.run_path(str(script), run_name="__main__")
