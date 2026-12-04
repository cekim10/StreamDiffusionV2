#!/usr/bin/env python3
"""Ablation R report (osdi/abl_rope/preregistration.md): composed RoPE re-rotation (expAR_*) vs the frozen Fig. 10 runs
(expF10_*: Versioned = ordered, Full). Uses fig10_report.run_record unchanged.

Amendment 1: R-H1 = composed fails the second-switch digest check (n_block_mismatch > 0) in >= 11 of the 12 valid runs at
      ages 150 / 240; R-C1 = at ages 10 / 60 (every shifted entry shifted at most once) no run mismatches or falls back.
R-H2: in the failing runs, median readiness per (workload, age) is within 15 % of the frozen Full arm's median, and the
      Sink base bytes are >= 90 % of a full Sink.
R-D1: mismatching blocks per (workload, age)."""
from __future__ import annotations

import argparse
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fig10_report as f10  # noqa: E402

OUT = f10.EVAL / "osdi" / "abl_rope"
FULL_SINK_B = 1_728_000_000


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", action="store_true")
    a = ap.parse_args()
    comp = f10.collect("", False, exp="expAR")
    froz = f10.collect("", False, exp="expF10")
    rows, h1_n, h1_fail, h2, c1 = [], 0, 0, {}, []
    for key, rs in comp.items():
        ok = [r for r in rs if r["valid"]]
        if not rs:
            continue
        fail = [r for r in ok if (r["n_block_mismatch"] or 0) > 0]
        if key[1] in (150, 240):
            h1_n += len(ok); h1_fail += len(fail)
        else:
            c1 += [len(fail) == 0 and not any(r["fallback"] for r in ok)]
        full = [r for r in froz.get(key, []) if r["valid"] and r["arm"] == "full"]
        ver = [r for r in froz.get(key, []) if r["valid"] and r["arm"] == "ver"]
        rf, rc, rv = med([r["readiness_s"] for r in full]), med([r["readiness_s"] for r in fail]), med([r["readiness_s"] for r in ver])
        bc = med([r["base_bytes"] for r in fail])
        h2[f"{key[0]}_a{key[1]}"] = None if key[1] not in (150, 240) else (rc is not None and rf is not None and abs(rc - rf) <= 0.15 * rf and bc is not None and bc >= 0.9 * FULL_SINK_B) if fail else None
        rows.append({"workload": key[0], "age": key[1], "valid": f"{len(ok)} / {len(rs)}", "fail": len(fail), "mismatch_blocks": [r["n_block_mismatch"] for r in ok],
                     "fallbacks": sum(r["fallback"] for r in ok), "readiness_composed": rc, "readiness_ordered": rv, "readiness_full": rf, "base_mb_composed": bc and bc / 1e6})
        if a.first:
            for r in rs:
                print(r["run"], "valid", r["valid"], {k: v for k, v in r["checks"].items() if not v}, "mismatch", r["n_block_mismatch"], "mode", r["base_mode"],
                      "readiness", r["readiness_s"], "why", r["validity_why"])
    if a.first:
        return
    v = {"R-C1": bool(c1) and all(c1), "R-H1": h1_n >= 11 and h1_fail >= 11, "R-H1_counts": f"{h1_fail} / {h1_n}", "R-H2": h2}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "abl_rope_results.json").write_text(json.dumps({"verdicts": v, "rows": rows}, indent=1, default=str))
    L = ["# Ablation R results", "", f"R-C1 {'PASS' if v['R-C1'] else 'FAIL'}; R-H1 {'SUPPORTED' if v['R-H1'] else 'NOT SUPPORTED'} ({v['R-H1_counts']} valid runs at ages 150 / 240 fail the digest); R-H2 {h2}", "",
         "| workload | age | valid | digest fails | fallbacks | mismatching blocks | readiness composed / ordered / full (s) | base composed (MB) |", "|---|---|---|---|---|---|---|---|"]
    f = lambda x: "-" if x is None else f"{x:.1f}"  # noqa: E731
    for r in rows:
        L.append(f"| {r['workload']} | {r['age']} | {r['valid']} | {r['fail']} | {r['fallbacks']} | {r['mismatch_blocks']} | "
                 f"{f(r['readiness_composed'])} / {f(r['readiness_ordered'])} / {f(r['readiness_full'])} | {f(r['base_mb_composed'])} |")
    (OUT / "abl_rope_results.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
