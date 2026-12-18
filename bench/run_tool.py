# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Run one masking tool over the evaluation sets and save what it masked.

    <python of the right venv> bench/run_tool.py --tool extratunnel_strict [--split heldout] [--datasets a b] [--limit N]

A runner lives in bench/runners/<tool>.py and defines
    NAME, VERSION, KIND, NOTES   strings
    setup()                      load models etc. (not timed)
    mask(text) -> [(start, end, label), ...]   character ranges the tool would hide

Output: bench/results/preds/<tool>/<dataset>_<split>.jsonl  (id, spans, ms) and meta.json
(latency per 1,000 characters after warm-up, peak resident memory of this process).
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H     # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool", required=True)
    ap.add_argument("--split", default="heldout")
    ap.add_argument("--datasets", nargs="*", default=H.DATASETS)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--sample-only", action="store_true", help="only documents in data/heldout_sample.jsonl")
    args = ap.parse_args()

    runner = importlib.import_module("runners." + args.tool)
    t0 = time.time()
    runner.setup()
    setup_s = time.time() - t0
    out_dir = os.path.join(H.PREDS, args.tool)
    os.makedirs(out_dir, exist_ok=True)
    meta_path = os.path.join(out_dir, "meta.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    meta.update({"name": runner.NAME, "version": runner.VERSION, "kind": runner.KIND, "install_ok": True,
                 "notes": runner.NOTES, "setup_seconds": round(setup_s, 1)})
    meta.setdefault("runs", {})
    sample_ids = None
    if args.sample_only:
        sample_ids = {json.loads(line)["id"] for line in open(os.path.join(H.DATA, "heldout_sample.jsonl"), encoding="utf-8")}

    for ds in args.datasets:
        docs = H.load(ds, args.split)
        if sample_ids is not None:
            docs = [d for d in docs if d["id"] in sample_ids]
        if args.limit:
            docs = docs[:args.limit]
        if not docs:
            continue
        for d in docs[:3]:                 # warm-up, not timed
            runner.mask(d["text"])
        total_ms = total_chars = 0.0
        errors = 0
        path = os.path.join(out_dir, "%s_%s.jsonl" % (ds, args.split))
        with open(path, "w", encoding="utf-8") as fh:
            for d in docs:
                t = time.perf_counter()
                try:
                    spans = runner.mask(d["text"])
                except Exception as exc:       # a tool that crashes on a document masks nothing there
                    spans, errors = [], errors + 1
                    if errors <= 3:
                        print("  error on %s: %s: %s" % (d["id"], type(exc).__name__, str(exc)[:120]), file=sys.stderr)
                ms = (time.perf_counter() - t) * 1000.0
                total_ms += ms
                total_chars += len(d["text"])
                fh.write(json.dumps({"id": d["id"], "spans": [[int(s[0]), int(s[1]), str(s[2]) if len(s) > 2 else ""] for s in spans],
                                     "ms": round(ms, 2)}) + "\n")
        meta["runs"]["%s_%s" % (ds, args.split)] = {
            "docs": len(docs), "chars": int(total_chars), "errors": errors,
            "ms_per_1k_chars": round(total_ms / total_chars * 1000.0, 2) if total_chars else None,
            "ms_per_doc": round(total_ms / len(docs), 1)}
        print("%-22s %-34s %5d docs  %8.2f ms per 1k chars  errors %d" % (args.tool, ds, len(docs), total_ms / total_chars * 1000.0, errors))
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    meta["peak_rss_mb"] = round(rss / (1024.0 * 1024.0) if sys.platform == "darwin" else rss / 1024.0)
    if hasattr(runner, "install_mb"):
        meta["install_mb"] = runner.install_mb()
    json.dump(meta, open(meta_path, "w"), indent=1)


if __name__ == "__main__":
    main()
