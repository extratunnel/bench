# SPDX-License-Identifier: AGPL-3.0-only
# SPDX-FileCopyrightText: 2026 ExtraTunnel (Someet Shende, Shivansh Dwivedi)
"""Score a tool that was run somewhere else (a paid API, another machine) from a predictions file.

    python3 bench/score_external.py --tool "Amazon Comprehend PII" --pred preds.jsonl \
        [--kind "commercial API"] [--version "2026-11"] [--notes "DetectPiiEntities, en"] \
        [--ms-per-1k-chars 12.3]

Input documents:  bench/data/heldout_sample.jsonl   (id, dataset, text, spans[{start,end,label}])
                  or any full held-out file bench/data/<dataset>_heldout.jsonl
Predictions file: JSON lines  {"id": "<document id>", "spans": [{"start": 0, "end": 5, "label": "NAME"}, ...]}
                  Offsets are character offsets into `text` (Python string indexes, end exclusive).
                  `spans` may also be [[start, end, label], ...]. A document with nothing found needs
                  a line with an empty list; documents without a line are left out of the score.

The tool is added to bench/results/summary.json and bench/RESULTS.md with the same metrics as the
others. Because it usually covers only the sample, compare it in the "held-out sample" table,
where every tool is scored on exactly the same documents.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness as H     # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool", required=True, help='display name, e.g. "Amazon Comprehend PII"')
    ap.add_argument("--pred", required=True)
    ap.add_argument("--kind", default="commercial API (run outside this machine)")
    ap.add_argument("--version", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--ms-per-1k-chars", type=float, default=None)
    ap.add_argument("--split", default="heldout")
    args = ap.parse_args()

    where = {}
    for ds in H.DATASETS:
        for d in H.load(ds, args.split):
            where[d["id"]] = (ds, len(d["text"]))
    by_ds, unknown, bad = {}, 0, 0
    with open(args.pred, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if r["id"] not in where:
                unknown += 1
                continue
            ds, n = where[r["id"]]
            spans = []
            for s in r.get("spans", []):
                a, b, lab = (s["start"], s["end"], s.get("label", "")) if isinstance(s, dict) else (s[0], s[1], s[2] if len(s) > 2 else "")
                if not (0 <= int(a) < int(b) <= n):
                    bad += 1
                    continue
                spans.append([int(a), int(b), str(lab)])
            by_ds.setdefault(ds, []).append({"id": r["id"], "spans": spans})
    if not by_ds:
        sys.exit("no usable predictions: ids must come from bench/data/heldout_sample.jsonl or a held-out file")
    slug = "external_" + re.sub(r"[^a-z0-9]+", "_", args.tool.lower()).strip("_")
    out_dir = os.path.join(H.PREDS, slug)
    os.makedirs(out_dir, exist_ok=True)
    runs = {}
    for ds, rows in by_ds.items():
        with open(os.path.join(out_dir, "%s_%s.jsonl" % (ds, args.split)), "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        runs["%s_%s" % (ds, args.split)] = {"docs": len(rows), "ms_per_1k_chars": args.ms_per_1k_chars}
    json.dump({"name": args.tool, "version": args.version, "kind": args.kind, "install_ok": True,
               "notes": (args.notes + " " if args.notes else "") + "Scored from a predictions file with bench/score_external.py.",
               "runs": runs}, open(os.path.join(out_dir, "meta.json"), "w"), indent=1)
    print("%s: %d documents in %d datasets (%d unknown ids skipped, %d spans with bad offsets dropped)"
          % (args.tool, sum(len(v) for v in by_ds.values()), len(by_ds), unknown, bad))
    subprocess.run([sys.executable, os.path.join(HERE, "score.py"), "--split", args.split, "--show", "heldout_sample"], check=True)
    if os.path.exists(os.path.join(HERE, "report.py")):
        subprocess.run([sys.executable, os.path.join(HERE, "report.py")], check=True)


if __name__ == "__main__":
    main()
