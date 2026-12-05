#!/usr/bin/env python3
"""Experiment CO (osdi/colo/preregistration.md): a bystander StreamDiffusionV2 session on the other GPU of the source and
destination hosts while a Drift migration runs on GPU 0.

The bystander is upstream `streamv2v/inference.py` (unmodified, as Fig. 8b / 14a) on a long looped dog input, run in this
process with `CausalStreamInferencePipeline.inference_stream` wrapped only to append one line per call to a JSONL file
(wall-clock end of the call and the call's own duration). The process runs until it is killed; the file is flushed per call.

    run   --label A --tag T [--loops 60]          on the host; CUDA_VISIBLE_DEVICES selects the GPU (upstream --gpu_id 0)
                                                  -> osdi/colo/bystander/{tag}_{label}.jsonl
    ctl   start|wait|stop|fetch --tag T [--labels A,B] [--gpu 1] [--min_calls 40] [--agent_hosts ...]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "tools", ROOT / "tools/eval"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import fig8_native as f8  # noqa: E402

OUT_REL = "results/evaluation/osdi/colo/bystander"
OUT = ROOT / OUT_REL
INP = ROOT / "results/evaluation/osdi/colo/_inputs"   # looped input and upstream output (not committed)


def stamps_rel(tag: str, label: str) -> str:
    return f"{OUT_REL}/{tag}_{label}.jsonl"


def prepare(loops: int) -> Path:
    src = ROOT / f8.WORKLOADS["dog"][0]
    dst = INP / f"dog_x{loops}.mp4"
    if not dst.exists():
        f8.loop_input(src, dst, loops)
    chk = f8.verify(src, dst, 1 + 4 * f8.CHUNKS_NEEDED)
    if not chk["equal"]:
        raise SystemExit(f"[CO] looped input {dst} does not decode to the repeated original frames: {chk}")
    return dst


def run(a):
    video = prepare(a.loops)
    OUT.mkdir(parents=True, exist_ok=True)
    path = ROOT / stamps_rel(a.tag, a.label)
    fh = open(path, "w", buffering=1)
    fh.write(json.dumps({"header": True, "label": a.label, "tag": a.tag, "t_start": time.time(), "loops": a.loops}) + "\n")
    from models.wan.causal_stream_inference import CausalStreamInferencePipeline
    orig = CausalStreamInferencePipeline.inference_stream
    n = {"calls": 0}

    def stamped(self, *args, **kwargs):
        t0 = time.perf_counter()
        out = orig(self, *args, **kwargs)
        import torch
        torch.cuda.synchronize()
        fh.write(json.dumps({"call": n["calls"], "t_wall": time.time(), "call_s": time.perf_counter() - t0}) + "\n")
        n["calls"] += 1
        return out

    CausalStreamInferencePipeline.inference_stream = stamped
    up = ["--config_path", f8.CONFIG, "--checkpoint_folder", f8.CKPT, "--output_folder", str(INP / f"out_{a.tag}_{a.label}"),
          "--prompt_file_path", f8.WORKLOADS["dog"][1], "--video_path", str(video), "--noise_scale", "0.8", "--height", "480",
          "--width", "832", "--fps", "16", "--step", "2", "--seed", "0", "--model_type", "T2V-1.3B", "--gpu_id", "0", "--profile"]
    sys.argv = ["streamv2v/inference.py", *up]
    sys.path.insert(0, str(ROOT / "streamv2v"))
    import runpy
    runpy.run_path(str(ROOT / "streamv2v/inference.py"), run_name="__main__")


def ctl(a):
    from d0_remote import agents
    labels = tuple(a.labels.split(","))
    ags = agents(labels, a.agent_hosts)
    if len(ags) != len(labels):
        raise SystemExit("[CO] an agent is not reachable")
    pids_f = ROOT / f"results/evaluation/osdi/colo/_pids_{a.tag}.json"
    if a.cmd == "start":
        pids = {}
        for lb, ag in ags.items():
            pids[lb] = ag.run(["python", "tools/eval/colo_bystander.py", "run", "--label", lb, "--tag", a.tag, "--loops", str(a.loops)],
                              log=f"results/evaluation/osdi/colo/_logs/{a.tag}_{lb}.log", env={"CUDA_VISIBLE_DEVICES": str(a.gpu)})
        pids_f.parent.mkdir(parents=True, exist_ok=True)
        pids_f.write_text(json.dumps(pids))
        print(f"[CO] {a.tag}: bystanders started on GPU {a.gpu}: {pids}", flush=True)
        return
    pids = json.loads(pids_f.read_text())
    if a.cmd == "wait":   # until every bystander has logged min_calls calls (steady state) or died
        t_end = time.time() + a.timeout
        while time.time() < t_end:
            counts = {}
            for lb, ag in ags.items():
                if not ag.poll(pids[lb])["running"]:
                    raise SystemExit(f"[CO] {a.tag}: bystander {lb} exited early (see osdi/colo/_logs)")
                try:
                    counts[lb] = sum(1 for ln in ag.read(stamps_rel(a.tag, lb)).splitlines() if '"call"' in ln)
                except Exception:  # noqa: BLE001
                    counts[lb] = 0
            if all(c >= a.min_calls for c in counts.values()):
                for lb, ag in ags.items():   # the bystander process must be on GPU a.gpu and not on GPU 0
                    q = lambda g: ag.exec(["nvidia-smi", "-i", str(g), "--query-compute-apps=pid", "--format=csv,noheader"])["stdout"].split()  # noqa: E731
                    if str(pids[lb]) in q(0) or str(pids[lb]) not in q(a.gpu):
                        raise SystemExit(f"[CO] {a.tag}: {lb}: bystander pid {pids[lb]} not on GPU {a.gpu} only (GPU 0 {q(0)}, GPU {a.gpu} {q(a.gpu)})")
                print(f"[CO] {a.tag}: bystanders steady {counts}; bystander pids on GPU {a.gpu} only, on {','.join(ags)}", flush=True)
                return
            time.sleep(5)
        raise SystemExit(f"[CO] {a.tag}: bystanders not steady after {a.timeout} s")
    if a.cmd == "stop":
        for lb, ag in ags.items():
            alive = ag.poll(pids[lb])["running"]
            if alive:
                ag.call(op="kill", pid=pids[lb])
            print(f"[CO] {a.tag}: bystander {lb} {'killed' if alive else 'had already exited (INVALID run)'}", flush=True)
            if not alive:
                (ROOT / f"results/evaluation/osdi/colo/_dead_{a.tag}_{lb}").write_text("bystander exited before stop\n")
        return
    if a.cmd == "fetch":   # copy remote stamp files next to the local ones (the orchestrator host is A)
        for lb, ag in ags.items():
            dst = ROOT / stamps_rel(a.tag, lb)
            txt = ag.read(stamps_rel(a.tag, lb))
            if not dst.exists() or dst.read_text() != txt:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(txt)
            n_calls = sum(1 for ln in txt.splitlines() if '"call"' in ln)
            print(f"[CO] {a.tag}: {lb} {n_calls} calls", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="op", required=True)
    r = sub.add_parser("run"); r.add_argument("--label", required=True); r.add_argument("--tag", required=True)
    r.add_argument("--loops", type=int, default=60)
    c = sub.add_parser("ctl"); c.add_argument("cmd", choices=["start", "wait", "stop", "fetch"]); c.add_argument("--tag", required=True)
    c.add_argument("--labels", default="A,B"); c.add_argument("--gpu", type=int, default=1); c.add_argument("--loops", type=int, default=60)
    c.add_argument("--min_calls", type=int, default=40); c.add_argument("--timeout", type=float, default=900); c.add_argument("--agent_hosts", default=None)
    a = ap.parse_args()
    run(a) if a.op == "run" else ctl(a)


if __name__ == "__main__":
    main()
