#!/usr/bin/env python3
"""Experiment CO report (osdi/colo/preregistration.md).

Per Drift run (expCO_<w>, Fig. 7 metrics via fig7_report.run_record) and its bystander stamps (osdi/colo/bystander):
bystander inter-call intervals, assigned to a window by the call's end time:
  W0     30 s before the migration starts (the Sink snapshot pause = A:source_prepared - serialize - pack/hash)
  Wm     migration start -> B:first_output
  Wr     B:replay_base -> B:resume (destination replay, inside Wm)
  Wp     B:first_output -> +30 s
CO-H1 destination host (B:1), CO-H2 source host (A:1): per workload, the median over valid runs of
median(Wm) / median(W0) <= 1.05. CO-H3: per workload, Drift's median delivery gap and TTFO-local within 10 % of the
frozen Fig. 7 Drift medians. CO-D1: Wr and Wp ratios, P95 ratios, W0 vs bystander-alone (steady co-location).
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/eval"))
import fig7_report as f7  # noqa: E402

EVAL = ROOT / "results/evaluation"
OUT = EVAL / "osdi/colo"
BY = OUT / "bystander"
WL = ("dog", "bfly")
H_RATIO, H3_TOL, W0_S, WP_S = 1.05, 0.10, 30.0, 30.0


def med(x):
    x = [v for v in x if v is not None]
    return st.median(x) if x else None


def p95(x):
    x = sorted(x)
    return x[min(len(x) - 1, int(0.95 * len(x)))] if x else None


def stamps(tag, lb):
    p = BY / f"{tag}_{lb}.jsonl"
    if not p.exists():
        return None
    rows = [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()]
    return [r for r in rows if "call" in r]


def intervals(rows, t0, t1):
    return [b["t_wall"] - a["t_wall"] for a, b in zip(rows, rows[1:]) if t0 <= b["t_wall"] < t1]


def events(d):
    ev = {}
    for r in csv.DictReader(open(d / "events.csv")):
        ev.setdefault(r["event"], []).append((float(r["t_wall"]), json.loads(r["detail"]) if r["detail"] else {}))
    return ev


def run_rec(d: Path, w: str) -> dict:
    r7 = f7.run_record(d, False)
    ev = events(d)
    t_prep, det = ev["A:source_prepared"][0]
    t_ms = t_prep - det.get("serialize_s", 0) - det.get("pack_hash_s", 0)
    t_first = ev["B:first_output"][0][0]
    t_rb, t_res = ev["B:replay_base"][0][0], ev["B:resume"][0][0]
    tag = f"co_{w}_rep{r7['rep']}"
    rec = {"run": d.name, "workload": w, "rep": r7["rep"], "fig7_valid": r7["valid"] and not r7["failed"], "fig7_why": r7["validity_why"],
           "gap_s": r7["delivery_gap_s"], "ttfo_s": r7["ttfo_local_s"], "tx_gb": r7["tx_bytes"] and r7["tx_bytes"] / 1e9, "by": {}}
    ok = rec["fig7_valid"]
    for lb in ("A", "B"):
        s = stamps(tag, lb)
        dead = (OUT / f"_dead_{tag}_{lb}").exists()
        if not s:
            rec["by"][lb] = {"valid": False, "why": "no stamps"}; ok = False; continue
        cover = s[0]["t_wall"] < t_ms - W0_S and s[-1]["t_wall"] > t_first + WP_S
        w0, wm, wr, wp = (intervals(s, t_ms - W0_S, t_ms), intervals(s, t_ms, t_first), intervals(s, t_rb, t_res),
                          intervals(s, t_first, t_first + WP_S))
        m0 = med(w0)
        b = {"valid": cover and not dead and len(w0) >= 10 and len(wm) >= 5, "why": [x for x, c in (("not covering W0..Wp", cover), ("exited early", not dead),
             ("<10 W0 calls", len(w0) >= 10), ("<5 Wm calls", len(wm) >= 5)) if not c],
             "n": [len(w0), len(wm), len(wr), len(wp)], "w0_med_s": m0,
             "ratio_m": med(wm) / m0 if m0 and wm else None, "ratio_r": med(wr) / m0 if m0 and wr else None,
             "ratio_p": med(wp) / m0 if m0 and wp else None, "p95_ratio_m": p95(wm) / p95(w0) if w0 and wm else None,
             "max_m_s": max(wm) if wm else None}
        rec["by"][lb] = b
        ok = ok and b["valid"]
    rec["valid"] = ok
    return rec


def alone():
    out = {}
    for lb in ("A", "B"):
        meds = []
        for p in sorted(BY.glob(f"co_alone_rep*_{lb}.jsonl")):
            s = [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()]
            s = [r for r in s if "call" in r and r["call"] >= 40]
            iv = [b["t_wall"] - a["t_wall"] for a, b in zip(s, s[1:])]
            if len(iv) >= 100:
                meds.append(st.median(iv))
        out[lb] = {"n_runs": len(meds), "median_s": med(meds), "per_run": meds}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--first", action="store_true")
    a = ap.parse_args()
    recs = {w: [run_rec(d, w) for d in sorted((EVAL / f"expCO_{w}").glob("policy=*")) if (d / "summary.json").exists()] for w in WL}
    if a.first:
        for w in WL:
            for r in recs[w]:
                print(json.dumps(r, indent=1, default=str))
        return
    froz = f7.collect("", False)
    ref = {w: {"gap_s": med([r["delivery_gap_s"] for r in froz[w] if r["policy"] == "precopy_replay" and r["valid"] and not r["failed"]]),
               "ttfo_s": med([r["ttfo_local_s"] for r in froz[w] if r["policy"] == "precopy_replay" and r["valid"] and not r["failed"]])} for w in WL}
    al = alone()
    cells, v = {}, {"CO-H1": True, "CO-H2": True, "CO-H3": True}
    for w in WL:
        ok = [r for r in recs[w] if r["valid"]]
        c = {"n_runs": len(recs[w]), "n_valid": len(ok), "invalid": [(r["run"], r["fig7_why"], {k: x["why"] for k, x in r["by"].items()}) for r in recs[w] if not r["valid"]],
             "gap_s": med([r["gap_s"] for r in ok]), "ttfo_s": med([r["ttfo_s"] for r in ok]), "tx_gb": med([r["tx_gb"] for r in ok]), "ref": ref[w]}
        for lb in ("A", "B"):
            c[lb] = {k: med([r["by"][lb][k] for r in ok]) for k in ("ratio_m", "ratio_r", "ratio_p", "p95_ratio_m", "w0_med_s", "max_m_s")}
            c[lb]["w0_vs_alone"] = c[lb]["w0_med_s"] / al[lb]["median_s"] if c[lb]["w0_med_s"] and al[lb]["median_s"] else None
        h1 = bool(ok) and c["B"]["ratio_m"] is not None and c["B"]["ratio_m"] <= H_RATIO
        h2 = bool(ok) and c["A"]["ratio_m"] is not None and c["A"]["ratio_m"] <= H_RATIO
        h3 = bool(ok) and all(c[k] is not None and ref[w][k] and abs(c[k] - ref[w][k]) <= H3_TOL * ref[w][k] for k in ("gap_s", "ttfo_s"))
        c["verdicts"] = {"CO-H1": h1, "CO-H2": h2, "CO-H3": h3}
        v["CO-H1"] &= h1; v["CO-H2"] &= h2; v["CO-H3"] &= h3
        cells[w] = c
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "colo_results.json").write_text(json.dumps({"verdicts": v, "cells": cells, "alone": al, "runs": recs}, indent=1, default=str))
    f = lambda x, n=3: "-" if x is None else f"{x:.{n}f}"  # noqa: E731
    L = ["# Experiment CO results (bystander on GPU 1 of the source and destination hosts)", "",
         " ; ".join(f"{k} {'SUPPORTED' if x else 'NOT SUPPORTED'}" for k, x in v.items()), "",
         "| workload | valid | dest B:1 Wm / W0 | B:1 replay Wr / W0 | B:1 post Wp / W0 | src A:1 Wm / W0 | A:1 Wp / W0 | P95 ratio B / A | gap (s) [Fig. 7] | TTFO (s) [Fig. 7] | GB |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for w, c in cells.items():
        L.append(f"| {w} | {c['n_valid']} / {c['n_runs']} | {f(c['B']['ratio_m'])} | {f(c['B']['ratio_r'])} | {f(c['B']['ratio_p'])} | {f(c['A']['ratio_m'])} | "
                 f"{f(c['A']['ratio_p'])} | {f(c['B']['p95_ratio_m'])} / {f(c['A']['p95_ratio_m'])} | {f(c['gap_s'], 2)} [{f(ref[w]['gap_s'], 2)}] | "
                 f"{f(c['ttfo_s'], 1)} [{f(ref[w]['ttfo_s'], 1)}] | {f(c['tx_gb'], 2)} |")
    L += ["", f"Bystander alone (no migration, calls >= 40): A {f(al['A']['median_s'], 4)} s, B {f(al['B']['median_s'], 4)} s per call "
          f"({al['A']['n_runs']} / {al['B']['n_runs']} runs); W0 / alone: " + ", ".join(f"{w} A {f(cells[w]['A']['w0_vs_alone'])} B {f(cells[w]['B']['w0_vs_alone'])}" for w in WL)]
    (OUT / "colo_results.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
