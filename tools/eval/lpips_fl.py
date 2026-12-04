#!/usr/bin/env python3
"""Experiment L (osdi/lpips/preregistration.md): LPIPS after a verified cutover on a fixed subset of the Fig. 13
conditions. Runs expFL_<input>_s0_S<S> (OTTER at S 70 / 74 / 78; P-sink at S 74), roles A = elves-02, B = elves-01,
frames dumped on B (results/evaluation/osdi/lpips/_dumps, not committed).

check    each run against its Fig. 13 sweep run (valid, same per-call PSNR series and Sink decision); writes check.json
compute  LPIPS (AlexNet, inputs in [-1, 1]) of every frame of k = 1-100 vs the same-seed reference; per call the median
         over its frames; first call, W1 / W2 / W3 medians; L-H1, L-H2, L-D1 -> lpips_results.{json,md}
         (run with a venv that has torch + lpips + av, never the experiment venv)

    elves-01:  python tools/eval/lpips_fl.py check
    elves-01:  ~/venv-plot/bin/python tools/eval/lpips_fl.py compute
"""
from __future__ import annotations

import argparse
import json
import re
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/eval"))
EVAL = ROOT / "results/evaluation"
OUT = EVAL / "osdi/lpips"
DUMPS = OUT / "_dumps"
INPUTS = ("dog", "bird", "boxing", "basketball", "hockey", "swimmer", "train", "audi", "circus", "bfly")
W1, W2, W3 = range(1, 9), range(9, 25), range(25, 101)


def records():
    import fig13_report as fr
    pat = fr.NAME
    fr.NAME = re.compile(pat.pattern.replace("expF13_", "expFL_"))
    try:
        out = []
        for d in sorted(EVAL.glob("expFL_*/policy=*")):
            if (d / "summary.json").exists():
                r = fr.run_record(d, dry=False)
                if r:
                    out.append(r)
        return out
    finally:
        fr.NAME = pat


def sweep_index():
    runs = json.loads((EVAL / "osdi/fig13/fig13_results.json").read_text())["runs"]
    return {(r["input"], r["seed"], r["S"], r["method"]): r for r in runs if r["rep"] in (1, None) and r["valid"]}


def check():
    import fig13_report as fr
    sw = sweep_index()
    res, ok_all = [], True
    for r in records():
        s = sw.get((r["input"], r["seed"], r["S"], r["method"]))
        swr = fr.run_record(EVAL / s["exp"] / s["run"], dry=False) if s else None
        same = bool(swr) and r["valid"] and fr.same_series(r, swr)
        ok_all &= same
        rid = json.loads((EVAL / r["exp"] / r["run"] / "summary.json").read_text())["run_id"]
        res.append({"input": r["input"], "S": r["S"], "method": r["method"], "exp": r["exp"], "run": r["run"], "run_id": rid,
                    "valid": r["valid"], "equal_to_sweep": same, "psnr_first": r["first_psnr"], "W3": r["W3"]})
        print(f"{r['exp']} {r['method']}: {'equal to its sweep run' if same else 'NOT USABLE'}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "check.json").write_text(json.dumps(res, indent=1))
    print(f"[L] {len(res)} runs, {'all equal to their sweep runs' if ok_all else 'some not usable'}")


def compute():
    import lpips
    import numpy as np
    import torch
    import vc_frames as vf

    net = lpips.LPIPS(net="alex", verbose=False)
    dev = "cuda" if torch.cuda.is_available() and "--cpu" not in sys.argv else "cpu"
    net = net.to(dev).eval()

    def t(x):   # [n, H, W, 3] uint8 -> [n, 3, H, W] in [-1, 1]
        return torch.from_numpy(np.ascontiguousarray(x)).permute(0, 3, 1, 2).float().div(127.5).sub(1.0).to(dev)

    rows = []
    for c in json.loads((OUT / "check.json").read_text()):
        if not c["equal_to_sweep"]:
            continue
        root = DUMPS / c["run_id"]
        calls = [c["S"] - 1 + k for k in range(1, 101)]
        ref, out = vf.read_calls(root / "REF_B", calls), vf.read_calls(root / "OUT_B", calls)
        per = {}
        with torch.no_grad():
            for k, call in zip(range(1, 101), calls):
                if call in ref and call in out:
                    per[k] = float(st.median(net(t(out[call]), t(ref[call])).flatten().tolist()))
        med = lambda ks: st.median([per[k] for k in ks if k in per]) if any(k in per for k in ks) else None  # noqa: E731
        rows.append({**{k: c[k] for k in ("input", "S", "method", "psnr_first", "W3")}, "lp_first": per.get(1), "lp_W1": med(W1), "lp_W2": med(W2),
                     "lp_W3": med(W3), "n_calls": len(per)})
        print(f"  {c['input']} S{c['S']} {c['method']}: first {per.get(1)}, W3 {med(W3)}")
    ot74 = {r["input"]: r for r in rows if r["method"] == "otter" and r["S"] == 74}
    ps74 = {r["input"]: r for r in rows if r["method"] == "psink"}
    pairs = [(i, ot74[i]["lp_first"], ps74[i]["lp_first"]) for i in INPUTS if i in ot74 and i in ps74]
    h1 = sum(1 for _, o, p in pairs if o is not None and p is not None and o < p)
    w3 = [r["lp_W3"] for r in rows if r["method"] == "otter" and r["lp_W3"] is not None]
    rho = None
    try:
        from scipy.stats import spearmanr
        xs = [(r["lp_W3"], r["W3"]) for r in rows if r["method"] == "otter" and r["lp_W3"] is not None and r["W3"] is not None]
        rho = float(spearmanr([a for a, _ in xs], [b for _, b in xs]).correlation) if len(xs) > 2 else None
    except ImportError:
        pass
    v = {"L-H1": len(pairs) == 10 and h1 >= 8, "L-H1_count": f"{h1} / {len(pairs)}", "L-H2": bool(w3) and st.median(w3) <= 0.10,
         "L-H2_median_W3": st.median(w3) if w3 else None, "n_otter": len(w3), "L-D1_rho_lpipsW3_psnrW3": rho}
    (OUT / "lpips_results.json").write_text(json.dumps({"verdicts": v, "rows": rows}, indent=1))
    f = lambda x: "-" if x is None else f"{x:.3f}"  # noqa: E731
    L = ["# Experiment L results (LPIPS, AlexNet; lower is better)", "",
         f"L-H1 {'SUPPORTED' if v['L-H1'] else 'NOT SUPPORTED'} (OTTER first-call LPIPS < P-sink in {v['L-H1_count']} inputs at S 74); "
         f"L-H2 {'SUPPORTED' if v['L-H2'] else 'NOT SUPPORTED'} (median W3 LPIPS {f(v['L-H2_median_W3'])} over {v['n_otter']} OTTER runs); "
         f"L-D1 Spearman(LPIPS W3, PSNR W3) {f(rho)}", "",
         "| input | S | method | LPIPS first | W1 | W2 | W3 | PSNR first | PSNR W3 |", "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (INPUTS.index(r["input"]), r["S"], r["method"])):
        L.append(f"| {r['input']} | {r['S']} | {r['method']} | {f(r['lp_first'])} | {f(r['lp_W1'])} | {f(r['lp_W2'])} | {f(r['lp_W3'])} | "
                 f"{f(r['psnr_first'])} | {f(r['W3'])} |")
    (OUT / "lpips_results.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:3]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["check", "compute"])
    ap.add_argument("--cpu", action="store_true")
    {"check": check, "compute": compute}[ap.parse_args().mode]()


if __name__ == "__main__":
    main()
