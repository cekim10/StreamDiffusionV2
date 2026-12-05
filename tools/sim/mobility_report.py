#!/usr/bin/env python3
"""Experiment MB report (osdi/fig_cluster/mobility_protocol.md, FROZEN): gain = 1 - median delay(OTTER, k) / median
delay(Unstaged) per (C, persist), medians over seeds; MB-H1 (10 Gbps |gain| < 0.10 everywhere), MB-H2 (1 Gbps
gain(p = 1) > gain(p = 0) for every k), MB-H3 (1 Gbps, p = 1, some k with gain >= 0.10), MB-D1 table. SIMULATED."""
import json
import statistics as st
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "results/evaluation/osdi/fig_cluster"
runs = json.loads((OUT / "sweep_mobility.json").read_text())["runs"]
P, K, C = (0.0, 0.5, 0.8, 1.0), (1, 2, 4), (1.0, 10.0)
delay = lambda r: r["no_local_after_move_s"].get("mean")  # noqa: E731
hit = lambda r: (sum(v for k, v in (r.get("migrations") or {}).items() if k in ("base_staged", "base_delta")) /  # noqa: E731
                 max(1, sum(v for k, v in (r.get("migrations") or {}).items() if k.startswith("base_")))) if isinstance(r.get("migrations"), dict) else None


def sel(meth, c, p, k=None):
    return [r for r in runs if r["method"] == meth and r["cfg"]["C_gbps"] == c and r["cfg"]["persist"] == p and (k is None or r["cfg"]["k_stage"] == k)]


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


rows, gain = [], {}
for c in C:
    for p in P:
        ub = med([delay(r) for r in sel("base", c, p)])
        rows.append({"C": c, "p": p, "method": "Unstaged", "k": "-", "delay": ub, "stalled": med([r["stalled_s_per_session_h"] for r in sel("base", c, p)]),
                     "local": med([r["local_frac"] for r in sel("base", c, p)]), "staging_gb": 0.0, "hit": med([hit(r) for r in sel("base", c, p)]), "gain": None})
        for k in K:
            rs = sel("otter", c, p, k)
            d = med([delay(r) for r in rs])
            g = None if (d is None or not ub) else 1 - d / ub
            gain[(c, p, k)] = g
            rows.append({"C": c, "p": p, "method": "OTTER", "k": k, "delay": d, "stalled": med([r["stalled_s_per_session_h"] for r in rs]),
                         "local": med([r["local_frac"] for r in rs]), "staging_gb": med([(r.get("bytes_per_session_h_gb") or {}).get("staging", 0.0) for r in rs]),
                         "hit": med([hit(r) for r in rs]), "gain": g})
h1 = all(abs(gain[(10.0, p, k)]) < 0.10 for p in P for k in K)
h2 = all(gain[(1.0, 1.0, k)] > gain[(1.0, 0.0, k)] for k in K)
h3 = any(gain[(1.0, 1.0, k)] >= 0.10 for k in K)
v = {"MB-H1": h1, "MB-H2": h2, "MB-H3": h3}
(OUT / "mobility_results.json").write_text(json.dumps({"verdicts": v, "rows": rows}, indent=1))
f = lambda x, n=2: "-" if x is None else f"{x:.{n}f}"  # noqa: E731
L = ["# Experiment MB results (SIMULATED)", "",
     f"MB-H1 {'SUPPORTED' if h1 else 'NOT SUPPORTED'}; MB-H2 {'SUPPORTED' if h2 else 'NOT SUPPORTED'}; MB-H3 {'SUPPORTED' if h3 else 'NOT SUPPORTED'}", "",
     "| C (Gbps) | persist | method | k | delay / move (s) | gain | stalled s / session-h | local share | staging GB / session-h | staged-hit rate |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    L.append(f"| {r['C']:g} | {r['p']} | {r['method']} | {r['k']} | {f(r['delay'], 1)} | {f(r['gain'], 3)} | {f(r['stalled'], 1)} | {f(r['local'], 3)} | "
             f"{f(r['staging_gb'], 1)} | {f(r['hit'], 2)} |")
(OUT / "mobility_results.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
